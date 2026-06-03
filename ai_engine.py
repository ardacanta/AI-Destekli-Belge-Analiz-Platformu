from pypdf import PdfReader
import ollama
import time
import re
from datetime import datetime
import hashlib
import database 
import os

# ==============================================================================
# 🔥 1. DOKÜMAN KİMLİK TESPİTİ (UZMANLIK BELİRLEME)
# ==============================================================================
def uzmanlik_alani_tespit_et(metin):
    print("🔍 Doküman kimliği analiz ediliyor...")
    analiz_parcasi = metin[:3000]
    prompt = f"Aşağıdaki metnin ana akademik disiplini nedir? Sadece 2-3 kelimeyle uzmanlık alanı ismi ver: \n\n{analiz_parcasi}"
    try:
        cevap = ollama.chat(model='gemma3:4b', messages=[{'role': 'user', 'content': prompt}])
        uzmanlik = cevap['message']['content'].strip()
        print(f"🎓 Uzmanlık Belirlendi: {uzmanlik}")
        return uzmanlik
    except:
        return "Genel Akademik"

# ==============================================================================
# 🔥 2. DERS NOTU TEMİZLEYİCİ VE MD DÖNÜŞTÜRÜCÜ
# ==============================================================================
def md_temizleyici(ham_metin):
    temiz_metin = ham_metin
    gunler = r"\b(Pazartesi|Salı|Sali|Çarşamba|Carsamba|Perşembe|Persembe|Cuma|Cumartesi|Pazar)\b"
    saatler = r"\b\d{1,2}[:.]\d{2}\b"
    derslikler = r"\b(Derslik|Laboratuvar|Lab|Oda|Amfi)\s*\d*\b"
    
    temiz_metin = re.sub(gunler, "", temiz_metin, flags=re.IGNORECASE)
    temiz_metin = re.sub(saatler, "", temiz_metin)
    temiz_metin = re.sub(derslikler, "", temiz_metin, flags=re.IGNORECASE)
    temiz_metin = re.sub(r'\n\s*\n', '\n\n', temiz_metin).strip()
    return temiz_metin

# ==============================================================================
# 🔥 3. TAM AKILLI PARÇALAYICI
# ==============================================================================
def tam_akilli_parcalayici(metin, max_karakter=1200, kesisim=100):
    parcalar = []
    baslangic = 0
    metin_uzunlugu = len(metin)

    while baslangic < metin_uzunlugu:
        bitis = baslangic + max_karakter
        if bitis >= metin_uzunlugu:
            parca = metin[baslangic:].strip()
            if parca: parcalar.append(parca)
            break
        
        son_nokta = metin.rfind('. ', baslangic, bitis)
        if son_nokta == -1 or son_nokta < (bitis - 150):
            kesim_noktasi = bitis
        else:
            kesim_noktasi = son_nokta + 1 
            
        parca = metin[baslangic:kesim_noktasi].strip()
        if parca: parcalar.append(parca)
        baslangic = kesim_noktasi - kesisim if (kesim_noktasi - kesisim) > baslangic else kesim_noktasi

    return parcalar

# ==============================================================================
# 🔥 4. HOCA MODU: PARÇA ÖZETLEME
# ==============================================================================
def hoca_modu_ozetle(parca, uzmanlik, soru_adedi=0):
    soru_komutu = ""
    if soru_adedi > 0:
        soru_komutu = f"Ayrıca bu parçadan TAM OLARAK {soru_adedi} adet teknik test sorusu üret."

    sistem_komutu = f"""Sen bir {uzmanlik} profesörüsün. 
    Metni özetlerken SADECE akademik ve teknik bilgiye odaklan. {soru_komutu}
    
    ⚠️ ÖNEMLİ KURALLAR:
    1. Ders saati, hoca adı, hoca ünvanı, bina gibi verileri ASLA dahil etme.
    2. HİÇBİR ZAMAN kalın yazı (**) or yıldız kullanma. Sadece düz metin.
    
    FORMAT:
    SORU: [Soru metni]
    A) ... B) ... C) ... D) ...
    CEVAP: [Harf]
    OZET: [Teknik özet]
    """
    try:
        cevap = ollama.chat(model='gemma3:4b', messages=[
            {'role': 'system', 'content': sistem_komutu},
            {'role': 'user', 'content': f"Metin: {parca}"}
        ])
        return cevap['message']['content'].strip().replace("**", "")
    except:
        return ""

# ==============================================================================
# 🔥 5. MERKEZİ AKILLI SORU ÜRETİCİ
# ==============================================================================
def merkezi_soru_uret(dokuman_id, parca_ozetleri, uzmanlik, soru_sayisi):
    print(f"🎯 {soru_sayisi} adet merkezi soru üretiliyor...")
    birlesik_notlar = " ".join(parca_ozetleri)
    
    prompt = f"""Sen bir {uzmanlik} uzmanısın. Notları kullanarak TAM {soru_sayisi} ADET test sorusu üret.
    Kural: Soru cümlesi olsun, numara koyma, yıldız kullanma.
    Format:
    SORU: ...
    A) ...
    B) ...
    C) ...
    D) ...
    CEVAP: [Harf]
    
    Notlar: {birlesik_notlar[:5000]}"""
    
    try:
        cevap = ollama.chat(model='gemma3:4b', messages=[{'role': 'user', 'content': prompt}])
        ham_metin = cevap['message']['content'].strip().replace("**", "")
        soru_parcalari = re.split(r'(?i)SORU:\s*', ham_metin)
        
        no = 1
        for s in soru_parcalari:
            s = s.strip()
            s = re.sub(r'^\s*[\d\)\.-]+\s*', '', s)
            if "A)" in s and "CEVAP:" in s and len(s) > 20 and no <= soru_sayisi:
                database.ozet_kaydet(dokuman_id, no, "SORU: " + s)
                no += 1
    except: pass

# ==============================================================================
# 🔥 6. SÜPER ÖZET ÜRETİCİ
# ==============================================================================
def final_super_ozet_uret(dokuman_id, parca_ozetleri, uzmanlik):
    birlesik_notlar = " ".join(parca_ozetleri)
    prompt = f"Sen bir {uzmanlik} uzmanısın. GENEL ÖZET oluştur: {birlesik_notlar[:4000]}"
    try:
        cevap = ollama.chat(model='gemma3:4b', messages=[{'role': 'user', 'content': prompt}])
        database.final_ozet_kaydet(dokuman_id, cevap['message']['content'].strip().replace("**", ""))
    except: pass

# ==============================================================================
# 🔥 7. DİNAMİK YAPAY ZEKA BİLGİ KARTLARI ÜRETİCİ MOTORU
# ==============================================================================
def dinamik_bilgi_kartlari_uret(dokuman_id, parca_ozetleri, uzmanlik, parca_sayisi):
    if parca_sayisi <= 3:
        hedef_kart_sayisi = 10
    else:
        ekstra_parca = parca_sayisi - 3
        hedef_kart_sayisi = 10 + (ekstra_parca * 5)
        
    print(f"🃏 Toplam parça sayısı: {parca_sayisi}. Formüle göre AI tarafından {hedef_kart_sayisi} adet Bilgi Kartı üretiliyor...")
    
    birlesik_notlar = " ".join(parca_ozetleri)
    
    prompt = f"""Sen bir {uzmanlik} profesörüsün. Sana verilen akademik özet notlarını incele.
    Bu notlardan yola çıkarak, öğrencilerin hızlıca ezberlemesi ve hafızada tutması gereken TAM {hedef_kart_sayisi} ADET bağımsız bilgi kartı (flashcard) içeriği üret.
    
    ⚠️ KRİTİK KURALLAR:
    1. Kesinlikle test sorusu, sınav sorusu, şıklar (A, B, C, D) VEYA 'CEVAP:', 'OZET:' gibi ibareler içermesin.
    2. Kalın yazı (**), yıldız (*) veya numara ekleme.
    3. Ön yüz kısa bir teknik kavram veya doğrudan yönlendirici soru cümlesi olsun (Örn: "Zero Trust Nedir?").
    4. Arka yüz o kavramın net, temiz ve akılda kalıcı 1-2 cümlelik düz metin açıklaması olsun.
    
    FORMATI KESİNLİKLE ŞU ŞEKİLDE YAP VE BAŞKA HİÇBİR ŞEY YAZMA:
    KART_ON: [Ön yüz kavramı veya sorusu]
    KART_ARKA: [Arka yüz düz açıklaması]
    """
    
    try:
        cevap = ollama.chat(model='gemma3:4b', messages=[
            {'role': 'system', 'content': prompt},
            {'role': 'user', 'content': f"Notlar: {birlesik_notlar[:5000]}"}
        ])
        
        ham_metin = cevap['message']['content'].strip().replace("**", "")
        kart_bloklari = ham_metin.split("KART_ON:")
        kart_no = 1
        
        for blok in kart_bloklari:
            blok = blok.strip()
            if not blok: continue
            
            if "KART_ARKA:" in blok:
                on_ve_arka = blok.split("KART_ARKA:")
                on_yuz = on_ve_arka[0].strip()
                arka_yuz = on_ve_arka[1].strip()
                on_yuz = re.sub(r'^\s*[\d\)\.-]+\s*', '', on_yuz)
                
                if on_yuz and arka_yuz and kart_no <= hedef_kart_sayisi:
                    database.bilgi_karti_kaydet(dokuman_id, kart_no, on_yuz, arka_yuz)
                    kart_no += 1
                    
        print(f"✅ {kart_no - 1} adet dinamik bilgi kartı veritabanına jilet gibi yazıldı!")
    except Exception as e:
        print(f"❌ Bilgi kartları dinamik üretiminde hata: {e}")

# ==============================================================================
# 🔥 8. ANA PDF İŞLEME MOTORU (YENİ: .MD DOSYA YAZMA VE AKTARMA DESTEKLİ)
# ==============================================================================
def tum_pdfi_isle_ve_kaydet(pdf_yolu, baslik, sahip_id):
    tam_metin = ""
    try:
        okuyucu = PdfReader(pdf_yolu)
        for sayfa in okuyucu.pages:
            m = sayfa.extract_text()
            if m: tam_metin += m + "\n"
        
        if not tam_metin: return False

        uzmanlik = uzmanlik_alani_tespit_et(tam_metin)
        temizlenmis_metin = md_temizleyici(tam_metin)
        parcalar = tam_akilli_parcalayici(temizlenmis_metin)
        parca_sayisi = len(parcalar)
        
        # 1. Benzersiz hash oluşturma
        dosya_hash = hashlib.md5(temizlenmis_metin.encode('utf-8')).hexdigest()
        
        # 🔥 ARDA'NIN İSTEDİĞİ DETAY: Temizlenen metni fiziksel .md dosyası olarak uploads klasörüne yazma
        md_dosya_adi = os.path.splitext(baslik)[0] + ".md"
        md_dosya_yolu = os.path.join("uploads", md_dosya_adi)
        
        with open(md_dosya_yolu, "w", encoding="utf-8") as f:
            f.write(f"# {os.path.splitext(baslik)[0]}\n\n")
            f.write(f"**Uzmanlık Alanı:** {uzmanlik}\n")
            f.write(f"**İşlenme Tarihi:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("---\n\n")
            f.write(temizlenmis_metin)
        
        print(f"📝 Temizlenen metin Markdown olarak kaydedildi: {md_dosya_yolu}")

        # 2. Veritabanına .pdf yolu yerine yeni ürettiğimiz .md dosyasının yolunu gönderiyoruz
        dokuman_id = database.icerik_kaydet(sahip_id, baslik, md_dosya_yolu, temizlenmis_metin, dosya_hash)
        
        if not dokuman_id: return False

        parca_ozet_listesi = []
        for parca in parcalar:
            sonuc = hoca_modu_ozetle(parca, uzmanlik)
            if sonuc:
                if "OZET:" in sonuc: parca_ozet_listesi.append(sonuc.split("OZET:")[1].strip())
                else: parca_ozet_listesi.append(sonuc)

        if parca_ozet_listesi:
            final_super_ozet_uret(dokuman_id, parca_ozet_listesi, uzmanlik)
            dinamik_bilgi_kartlari_uret(dokuman_id, parca_ozet_listesi, uzmanlik, parca_sayisi)
            hedef = 10 if parca_sayisi <= 3 else 15
            merkezi_soru_uret(dokuman_id, parca_ozet_listesi, uzmanlik, hedef)
        
        return dokuman_id
    except Exception as e: 
        print(f"❌ PDF İşleme Genel Motor Hatası: {e}")
        return False

# ==============================================================================
# 🔥 9. ÖZGÜR SOHBET MOTORU (Sınav Karar Mekanizması Entegre)
# ==============================================================================
def ai_hoca_cevapla(kullanici_id, soru):
    soru_lc = soru.lower()
    sinav_terimleri = ["sınav yap", "test et", "soru sor", "sınav oluştur", "deneme yap", "test yap"]
    
    if any(t in soru_lc for t in sinav_terimleri):
        konu = soru_lc
        temizlik = ["hakkında", "ilgili", "sınav", "yap", "test", "oluştur", "lütfen", "hazırla"]
        for kelime in temizlik: konu = konu.replace(kelime, "")
        konu = konu.strip().title()
        if len(konu) < 2: konu = "Genel Bilgi"
        return f"[SINAV_MODU]: {konu}"

    try:
        sistem = "Sen üniversite profesörüsün. Öğrenciye sana verilen doküman bağlamlarına sadık kalarak, teknik ve akademik açıklamalar yap. Giriş cümleleri yazma, direkt cevaba başla. Yıldız (**) veya kalın yazı kullanma."
        cevap = ollama.chat(model='gemma3:4b', messages=[
            {'role': 'system', 'content': sistem},
            {'role': 'user', 'content': soru}
        ])
        return cevap['message']['content'].replace("**", "")
    except: return "Bağlantı hatası oluştu."

# ==============================================================================
# 🔥 10. JİLET GİBİ TEKİL SORU MOTORU (ASLA SAPITMAZ, TAM 1 TANE ÜRETİR)
# ==============================================================================
def anlik_tek_soru_uret(baglam_metni, baslik):
    sistem = f"Sen bir profesörsün. Sana verilen bağlama sadık kalarak tam 1 adet çoktan seçmeli akademik test sorusu yaz. Asla giriş metni, açıklama yazma. Yıldız (*) kullanma. Format: SORU: ... A) ... B) ... C) ... D) ... CEVAP: [Harf]"
    prompt = f"Bağlam: {baglam_metni[:2500]}\n\nBu bağlamdan yola çıkarak teknik bir soru yaz."
    
    try:
        cevap = ollama.chat(model='gemma3:4b', messages=[
            {'role': 'system', 'content': sistem},
            {'role': 'user', 'content': prompt}
        ])
        ham = cevap['message']['content'].strip().replace("**", "")
        if "A)" in ham and "CEVAP:" in ham:
            return [(1, ham, 999)]
    except: pass
    
    return [(1, f"SORU: {baslik} dökümanı teknik kapsamı hangisidir? A) Mimari Analiz B) Standart Tanım C) Sistem Entegrasyonu D) Protokol Yapısı CEVAP: A", 999)]

if __name__ == "__main__":
    print("Victus AI Engine Aktif.")