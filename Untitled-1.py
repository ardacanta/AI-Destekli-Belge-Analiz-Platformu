from pypdf import PdfReader
import ollama  
import json    
import time # 🚨 İşlem süresini ölçmek için eklendi

def tam_akilli_parcalayici(metin, max_karakter=1000, kesisim=150):
    parcalar = []
    baslangic = 0
    metin_uzunlugu = len(metin)

    while baslangic < metin_uzunlugu:
        eski_baslangic = baslangic 
        bitis = baslangic + max_karakter
        
        if bitis >= metin_uzunlugu:
            parca = metin[baslangic:metin_uzunlugu].strip()
            if parca:
                parcalar.append(parca)
            break
        
        son_nokta = metin.rfind('. ', baslangic, bitis)
        son_satir = metin.rfind('\n', baslangic, bitis)
        son_bosluk = metin.rfind(' ', baslangic, bitis)
        
        if son_nokta > baslangic:
            kesim_noktasi = son_nokta + 1
        elif son_satir > baslangic:
            kesim_noktasi = son_satir
        elif son_bosluk > baslangic:
            kesim_noktasi = son_bosluk
        else:
            kesim_noktasi = bitis 
            
        parca = metin[baslangic:kesim_noktasi].strip()
        if parca:
            parcalar.append(parca)
            
        yeni_baslangic = kesim_noktasi - kesisim
        
        if yeni_baslangic > baslangic:
            ilk_bosluk = metin.find(' ', yeni_baslangic, kesim_noktasi)
            if ilk_bosluk != -1:
                baslangic = ilk_bosluk + 1
            else:
                baslangic = yeni_baslangic
        else:
            baslangic = kesim_noktasi
            
        if baslangic <= eski_baslangic:
            baslangic = eski_baslangic + max_karakter 

    return parcalar


def pdf_oku_ve_parcala(pdf_yolu, parca_boyutu=1000, kesisim=150):
    tam_metin = ""
    
    try:
        okuyucu = PdfReader(pdf_yolu)
        for sayfa in okuyucu.pages:
            metin = sayfa.extract_text()
            if metin:
                tam_metin += metin + "\n"
    except Exception as e:
        print(f"Hata oluştu: {e}")
        return [] 
        
    print(f"✅ PDF başarıyla okundu! Toplam karakter sayısı: {len(tam_metin)}")
    
    parcalar = tam_akilli_parcalayici(tam_metin, max_karakter=parca_boyutu, kesisim=kesisim)
        
    print(f"✅ Metin toplam {len(parcalar)} akıllı parçaya ayrıldı.\n")
    return parcalar 

# ==========================================
# 🚀 OTOMATİK SORU BANKASI JENERATÖRÜ
# ==========================================

dosya_yolu = r"C:\Users\ardac\Desktop\TASARIM2.2\1.Giriş.pdf"

elde_edilen_parcalar = pdf_oku_ve_parcala(dosya_yolu)

if elde_edilen_parcalar and len(elde_edilen_parcalar) > 0:
    print("="*50)
    print("🧠 YAPAY ZEKA SERİ ÜRETİM HATTI BAŞLATILIYOR (gemma3:4b)...")
    print("="*50)
    
    soru_bankasi = [] # Üretilen tüm JSON'ları burada toplayacağız
    
    # 🚨 TEST İÇİN SADECE İLK 3 PARÇAYI İŞLİYORUZ (Hepsini işlemek istersen 3 yerine len(elde_edilen_parcalar) yazabilirsin)
    islem_limiti = min(3, len(elde_edilen_parcalar))
    
    baslangic_zamani = time.time()
    
    for i in range(islem_limiti):
        parca = elde_edilen_parcalar[i]
        print(f"\n⏳ {i+1}/{islem_limiti}. Parça yapay zekaya gönderiliyor...")
        
        sistem_komutu = f"""
        Sen üniversite öğrencileri için soru hazırlayan katı bir veri üretme makinesisin. 
        Sana verilen ders notu parçasını okuyup, SADECE VE SADECE aşağıdaki JSON formatında çıktı vereceksin.
        Asla 'Merhaba', 'İşte soru', 'Not' gibi sohbet kelimeleri kullanma. Yalnızca geçerli bir JSON kodu yaz.

        KURALLAR:
        1. En fazla 3 cümlelik bir özet çıkar.
        2. Metne dayalı, üniversite seviyesinde zorlayıcı 1 adet çoktan seçmeli soru (A, B, C, D) üret.
        3. KESİNLİKLE olumsuz soru kökü (değildir, en azdır, yapılamaz) KULLANMA. Soru daima olumlu bir bilgi istesin.
        4. Doğru cevap metinle doğrudan kanıtlanabilir olmalı.

        KULLANACAĞIN JSON ŞABLONU (Bu şablonun dışına çıkma):
        {{
          "parca_no": {i+1},
          "ozet": "Buraya özet gelecek.",
          "soru_metni": "Buraya soru cümlesi gelecek.",
          "A": "A şıkkı metni",
          "B": "B şıkkı metni",
          "C": "C şıkkı metni",
          "D": "D şıkkı metni",
          "dogru_cevap": "B",
          "aciklama": "Doğru cevabın nedeni."
        }}

        Ders Notu Parçası:
        {parca}
        """
        
        try:
            cevap = ollama.chat(model='gemma3:4b', messages=[
                {
                    'role': 'user',
                    'content': sistem_komutu
                }
            ], format='json') 
            
            ham_cevap = cevap['message']['content']
            json_veri = json.loads(ham_cevap) 
            
            soru_bankasi.append(json_veri)
            print(f"✅ {i+1}. Parça başarıyla işlendi ve soru bankasına eklendi!")
            
        except json.JSONDecodeError:
            print(f"❌ {i+1}. Parçada yapay zeka JSON kuralına uymadı, bu parça atlanıyor.")
        except Exception as e:
            print(f"❌ {i+1}. Parçada beklenmeyen bir hata oluştu: {e}")

    # Döngü bitti, şimdi tüm verileri tek bir JSON dosyasına kaydediyoruz
    bitis_zamani = time.time()
    gecen_sure = round(bitis_zamani - baslangic_zamani, 1)
    
    if soru_bankasi:
        kayit_dosyasi = "soru_bankasi.json"
        with open(kayit_dosyasi, "w", encoding="utf-8") as dosya:
            json.dump(soru_bankasi, dosya, ensure_ascii=False, indent=4)
            
        print("\n" + "="*50)
        print(f"🎉 İŞLEM TAMAMLANDI! (Geçen Süre: {gecen_sure} saniye)")
        print(f"📂 Toplam {len(soru_bankasi)} adet soru ve özet '{kayit_dosyasi}' dosyasına kaydedildi.")
        print("="*50)
    else:
        print("\n❌ Soru bankasına hiçbir veri eklenemedi.")