from fastapi import FastAPI, Request, Form, File, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
import uvicorn
import database
import ai_engine
import os
import shutil
import traceback
import re

app = FastAPI()

app.add_middleware(SessionMiddleware, secret_key="arda_victus_2026_super_secret")

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

templates = Jinja2Templates(directory="templates")

UPLOAD_DIR = "uploads"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

database.tablolari_olustur()

def get_user(request: Request):
    return request.session.get("user_id")

@app.get("/", response_class=HTMLResponse)
@app.get("/login", response_class=HTMLResponse)
async def login_sayfasi(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")

@app.get("/register", response_class=HTMLResponse)
async def register_sayfasi(request: Request):
    return templates.TemplateResponse(request=request, name="register.html")

@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login")

@app.get("/index", response_class=HTMLResponse)
async def ana_sayfa_paneli(request: Request):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")
    
    conn = database.baglanti_kur()
    cursor = conn.cursor()
    cursor.execute('SELECT ad_soyad, profil_resmi FROM kullanicilar WHERE id = ?', (uid,))
    user = cursor.fetchone()
    conn.close()
    
    return templates.TemplateResponse(request=request, name="index.html", context={"user": user})

# 🔥 GÜNCELLENEN ROTA: ATAÇ BUTONU İÇİN VERİLERİ HTML'E GÖNDERİYORUZ
@app.get("/sohbet", response_class=HTMLResponse)
async def sohbet_sayfasi(request: Request):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")
    
    conn = database.baglanti_kur()
    cursor = conn.cursor()
    cursor.execute('SELECT id, ad_soyad, profil_resmi FROM kullanicilar WHERE id = ?', (uid,))
    user_data = cursor.fetchone()
    conn.close()
    
    # Yeni eklenen veritabanı fonksiyonları ile kullanıcının geçmişini çekiyoruz
    k_ozetler = database.kullanici_gecmis_ozetlerini_getir(uid)
    k_pdfler = database.kullanici_gecmis_pdflerini_getir(uid)
    k_sinavlar = database.kullanici_gecmis_sinavlarini_getir(uid)
    
    return templates.TemplateResponse(request=request, name="sohbet.html", 
                                      context={
                                          "user": user_data,
                                          "k_ozetler": k_ozetler,
                                          "k_pdfler": k_pdfler,
                                          "k_sinavlar": k_sinavlar
                                      })

@app.get("/ai-hoca", response_class=HTMLResponse)
async def ai_hoca_sayfasi(request: Request, session_id: int = None): 
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")
    
    conn = database.baglanti_kur()
    cursor = conn.cursor()
    cursor.execute('SELECT id, baslik FROM icerikler WHERE sahip_id = ? ORDER BY tarih DESC LIMIT 10', (uid,))
    pdfler = cursor.fetchall()
    
    cursor.execute('SELECT id, ad_soyad, profil_resmi FROM kullanicilar WHERE id = ?', (uid,))
    user_data = cursor.fetchone()
    conn.close()
    
    sohbetler = database.ai_oturum_listesi_getir(uid)
    gecmis_mesajlar = []
    if session_id:
        gecmis_mesajlar = database.ai_mesajlari_getir(session_id)
    
    return templates.TemplateResponse(request=request, name="ai_hoca.html", 
                                      context={"user": user_data, "pdfler": pdfler, 
                                               "sohbetler": sohbetler, "gecmis_mesajlar": gecmis_mesajlar, 
                                               "aktif_oturum_id": session_id})

# 🔥 TAM 20 SORU GARANTİLİ ARDA'NIN KARMA SINAV MOTORU
@app.get("/ai-genel-sinav", response_class=HTMLResponse)
async def ai_genel_sinav(request: Request, konular: str = None, pdf_ids: str = None):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")

    # Seçili PDF'ler varsa (Her PDF için tam 10 soru üretilecek)
    if pdf_ids:
        id_listesi = [int(x.strip()) for x in pdf_ids.split(",") if x.strip()]
        tum_sorular = []
        
        conn = database.baglanti_kur()
        cursor = conn.cursor()
        
        for pid in id_listesi:
            cursor.execute('SELECT baslik, tam_ozet FROM icerikler i LEFT JOIN final_ozetler f ON i.id = f.dokuman_id WHERE i.id = ?', (pid,))
            res = cursor.fetchone()
            pdf_baslik = res[0] if res else "Döküman"
            pdf_baglam = res[1] if res and res[1] else "Genel akademik içerik"
            
            print(f"🎲 {pdf_baslik} için tam 10 adet soru döngüsü başlatılıyor...")
            # Jilet gibi 10 soru üretimi için tek tek çağırıyoruz
            for i in range(10):
                soru_listesi = ai_engine.anlik_tek_soru_uret(pdf_baglam, pdf_baslik)
                if soru_listesi:
                    yeni_no = len(tum_sorular) + 1
                    tum_sorular.append((yeni_no, soru_listesi[0][1], 9000 + yeni_no))
                
        conn.close()
        yeni_sorular = tum_sorular
        baslik = f"🧠 Karma Sınav - Seçilen {len(id_listesi)} PDF Harmanı (Toplam {len(yeni_sorular)} Soru)"
        
    elif konular:
        konu_listesi = [k.strip() for k in konular.split(",")]
        tum_sorular = []
        
        for konu in konu_listesi:
            for _ in range(5):
                soru_listesi = ai_engine.anlik_tek_soru_uret(konu, "Genel Konu")
                if soru_listesi:
                    yeni_no = len(tum_sorular) + 1
                    tum_sorular.append((yeni_no, soru_listesi[0][1], 9000 + yeni_no))
                
        yeni_sorular = tum_sorular
        baslik = f"🧠 Akıllı Asistan - Özel Karma Sınav ({len(yeni_sorular)} Soru)"
    else:
        tum_sorular = []
        for _ in range(5):
            soru_listesi = ai_engine.anlik_tek_soru_uret("Genel Bilgi", "Genel Kültür")
            if soru_listesi:
                yeni_no = len(tum_sorular) + 1
                tum_sorular.append((yeni_no, soru_listesi[0][1], 9000 + yeni_no))
        yeni_sorular = tum_sorular
        baslik = "🧠 Akıllı Asistan - Taptaze Canlı Sınav"

    return templates.TemplateResponse(request=request, name="sinav_ekrani.html", 
                                    context={"sorular": yeni_sorular, "baslik": baslik, "icerik_id": 0})

@app.get("/ai-konu-sinavi", response_class=HTMLResponse)
async def ai_konu_sinavi(request: Request, konu: str):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")

    tum_sorular = []
    for _ in range(5):
        soru_listesi = ai_engine.anlik_tek_soru_uret(konu, "Spesifik Konu")
        if soru_listesi:
            yeni_no = len(tum_sorular) + 1
            tum_sorular.append((yeni_no, soru_listesi[0][1], 9000 + yeni_no))
            
    baslik_metni = f"🧠 Akıllı Asistan - Konu: {konu[:25]}..." 
    
    return templates.TemplateResponse(request=request, name="sinav_ekrani.html", 
                                    context={"sorular": tum_sorular, "baslik": baslik_metni, "icerik_id": 0})

@app.get("/sosyal", response_class=HTMLResponse)
async def sosyal_akis(request: Request):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")
    
    conn = database.baglanti_kur()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT ap.id, ap.paylasim_tipi, ap.referans_id, ap.aciklama, ap.tarih, 
               k.ad_soyad, k.profil_resmi,
               (SELECT COUNT(*) FROM begeniler WHERE paylasim_id = ap.id) as begeni_sayisi,
               s.basari_orani, s.sinav_basligi, ap.kullanici_id
        FROM akis_paylasimlari ap
        JOIN kullanicilar k ON ap.kullanici_id = k.id
        LEFT JOIN sinav_sonuclari s ON ap.referans_id = s.id AND ap.paylasim_tipi = 'sinav'
        ORDER BY ap.tarih DESC
    ''')
    paylasimlar_raw = cursor.fetchall()
    
    paylasim_listesi = []
    for p in paylasimlar_raw:
        pid = p[0]
        cursor.execute('''
            SELECT y.yorum_metni, y.tarih, k.ad_soyad, k.profil_resmi 
            FROM yorumlar y
            JOIN kullanicilar k ON y.kullanici_id = k.id
            WHERE y.paylasim_id = ?
            ORDER BY y.tarih ASC
        ''', (pid,))
        yorumlar = cursor.fetchall()
        
        ozet_basligi = None
        if p[1] == 'ozet':
            cursor.execute('SELECT baslik FROM icerikler WHERE id = ?', (p[2],))
            res = cursor.fetchone()
            ozet_basligi = res[0] if res else "Ders Özeti"

        paylasim_listesi.append({
            "detay": list(p) + [ozet_basligi], 
            "yorumlar": yorumlar
        })
    
    cursor.execute('SELECT ad_soyad, profil_resmi FROM kullanicilar WHERE id = ?', (uid,))
    user = cursor.fetchone()
    conn.close()
    
    return templates.TemplateResponse(request=request, name="sosyal.html", 
                                    context={"user": user, "paylasimlar": paylasim_listesi})

@app.get("/ozet-det/{paylasim_id}", response_class=HTMLResponse)
async def ozet_detay_goruntule(request: Request, paylasim_id: int):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")
    
    conn = database.baglanti_kur()
    cursor = conn.cursor()
    
    cursor.execute('SELECT referans_id FROM akis_paylasimlari WHERE id = ?', (paylasim_id,))
    ref = cursor.fetchone()
    
    real_icerik_id = ref[0] if ref else paylasim_id

    cursor.execute('SELECT baslik FROM icerikler WHERE id = ?', (real_icerik_id,))
    res_b = cursor.fetchone()
    baslik = res_b[0] if res_b else "İçerik Detayı"
    
    cursor.execute('SELECT tam_ozet FROM final_ozetler WHERE dokuman_id = ?', (real_icerik_id,))
    res_f = cursor.fetchone()
    genel_ozet = res_f[0] if res_f else None
    
    cursor.execute('SELECT parca_no, ozet_metni FROM parca_ozetler WHERE dokuman_id = ? ORDER BY parca_no ASC', (real_icerik_id,))
    ham_parcalar = cursor.fetchall()
    
    temiz_parcalar = []
    for p in ham_parcalar:
        no, metin = p[0], p[1]
        if "OZET:" in metin: metin = metin.split("OZET:")[1].strip()
        elif "ÖZET:" in metin: metin = metin.split("ÖZET:")[1].strip()
        temiz_parcalar.append((no, metin))
    
    cursor.execute('SELECT ad_soyad, profil_resmi FROM kullanicilar WHERE id = ?', (uid,))
    user = cursor.fetchone()
    conn.close()
    
    return templates.TemplateResponse(request=request, name="ozet_detay.html", 
                                    context={
                                        "user": user, 
                                        "baslik": baslik, 
                                        "genel_ozet": genel_ozet, 
                                        "parcalar": temiz_parcalar
                                    })

@app.get("/kaydedilenler", response_class=HTMLResponse)
async def kaydedilenler_sayfasi(request: Request):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")
    conn = database.baglanti_kur()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT ap.paylasim_tipi, ap.referans_id, ap.aciklama, k.ad_soyad, s.sinav_basligi, ap.id
        FROM kaydedilenler_tablosu kt
        JOIN akis_paylasimlari ap ON kt.paylasim_id = ap.id
        JOIN kullanicilar k ON ap.kullanici_id = k.id
        LEFT JOIN sinav_sonuclari s ON ap.referans_id = s.id AND ap.paylasim_tipi = 'sinav'
        WHERE kt.kullanici_id = ?
        ORDER BY kt.tarih DESC
    ''', (uid,))
    kayitlar = cursor.fetchall()
    
    cursor.execute('SELECT ad_soyad, profil_resmi FROM kullanicilar WHERE id = ?', (uid,))
    user = cursor.fetchone()
    conn.close()
    return templates.TemplateResponse(request=request, name="kaydedilen.html", context={"user": user, "kayitlar": kayitlar})

@app.get("/sinavlar", response_class=HTMLResponse)
async def sinavlar_sayfasi(request: Request):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")
    
    try:
        conn = database.baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, sinav_basligi, tarih, dogru_sayisi, yanlis_sayisi, basari_orani 
            FROM sinav_sonuclari WHERE kullanici_id = ? ORDER BY tarih DESC
        ''', (uid,))
        sonuclar = cursor.fetchall()
        
        cursor.execute('SELECT ad_soyad, profil_resmi FROM kullanicilar WHERE id = ?', (uid,))
        user = cursor.fetchone()
        conn.close()
        return templates.TemplateResponse(request=request, name="sinavlar.html", context={"sonuclar": sonuclar, "user": user})
    except:
        return templates.TemplateResponse(request=request, name="sinavlar.html", context={"sonuclar": [], "user": None})

@app.get("/sinav-baslat", response_class=HTMLResponse)
async def sinav_ekrani_getir(request: Request, icerik_id: int = None):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")

    try:
        conn = database.baglanti_kur()
        cursor = conn.cursor()
        
        target_id = icerik_id
        if not target_id:
            cursor.execute('SELECT id FROM icerikler WHERE sahip_id = ? ORDER BY id DESC LIMIT 1', (uid,))
            son_icerik = cursor.fetchone()
            target_id = son_icerik[0] if son_icerik else None

        if target_id:
            cursor.execute('SELECT baslik FROM icerikler WHERE id = ?', (target_id,))
            icerik_baslik = cursor.fetchone()[0]
            cursor.execute('SELECT parca_no, ozet_metni, id FROM parca_ozetler WHERE dokuman_id = ?', (target_id,))
            sorular = cursor.fetchall()
            final_icerik_id = target_id
        else:
            sorular, icerik_baslik, final_icerik_id = [], "PDF Yüklemediniz", 0
            
        conn.close()
        return templates.TemplateResponse(request=request, name="sinav_ekrani.html", 
                                        context={"sorular": sorular, "baslik": icerik_baslik, "icerik_id": final_icerik_id})
    except Exception as e:
        return RedirectResponse(url="/index")

@app.get("/gecmis-pdfler", response_class=HTMLResponse)
async def pdfler_sayfasi(request: Request):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")
    try:
        conn = database.baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('SELECT baslik, tarih, dosya_yolu FROM icerikler WHERE sahip_id = ? ORDER BY tarih DESC', (uid,))
        pdfler = cursor.fetchall()
        
        cursor.execute('SELECT ad_soyad, profil_resmi FROM kullanicilar WHERE id = ?', (uid,))
        user = cursor.fetchone()
        conn.close()
        return templates.TemplateResponse(request=request, name="gecmis_pdfler.html", context={"pdfler": pdfler, "user": user})
    except:
        return templates.TemplateResponse(request=request, name="gecmis_pdfler.html", context={"pdfler": [], "user": None})

@app.post("/ai-oturum-sil")
async def ai_oturum_sil(ids: str = Form(...)):
    id_listesi = [int(i) for k in ids.split(',') if (i := k.strip())]
    for oid in id_listesi:
        database.ai_oturum_sil(oid) 
    return {"status": "ok"}

@app.get("/kullanici-ara")
async def kullanici_ara(request: Request, q: str):
    uid = get_user(request)
    if not uid: return [] 
    
    conn = database.baglanti_kur()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, ad_soyad, profil_resmi 
        FROM kullanicilar 
        WHERE ad_soyad LIKE ? AND id != ?
        LIMIT 10
    ''', (f'%{q}%', uid))
    sonuclar = cursor.fetchall()
    conn.close()
    
    return [{"id": s[0], "ad_soyad": s[1], "profil_resmi": s[2]} for s in sonuclar]

@app.get("/gecmis-ozetler", response_class=HTMLResponse)
async def ozetler_sayfasi(request: Request):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")
    try:
        conn = database.baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT i.id, i.baslik, i.tarih, f.tam_ozet
            FROM icerikler i
            LEFT JOIN final_ozetler f ON i.id = f.dokuman_id
            WHERE i.sahip_id = ?
            ORDER BY i.tarih DESC
        ''', (uid,))
        satirlar = cursor.fetchall()
        
        cursor.execute('SELECT ad_soyad, profil_resmi FROM kullanicilar WHERE id = ?', (uid,))
        user = cursor.fetchone()
        conn.close()

        final_ozet_listesi = []
        for satir in satirlar:
            if "[Kaydedilen]" not in satir[1] and "[K]" not in satir[1]:
                final_ozet_listesi.append({
                    "dokuman_id": satir[0],
                    "baslik": satir[1],
                    "tarih": satir[2],
                    "final_ozet": satir[3] if satir[3] else "Bu döküman için henüz bir final özeti oluşturulmamış."
                })

        return templates.TemplateResponse(request=request, name="gecmis_ozetler.html", 
                                        context={"ozetler": final_ozet_listesi, "user": user})
    except Exception as e:
        print(f"🔥 Geçmiş Özetler Hatası: {e}")
        return templates.TemplateResponse(request=request, name="gecmis_ozetler.html", context={"ozetler": [], "user": None})

@app.get("/bilgi-kartlari", response_class=HTMLResponse)
async def bilgi_kartlari_sayfasi(request: Request, dokuman_id: int = None):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")
    
    try:
        if dokuman_id:
            kartlar_ham = database.dokuman_bilgi_kartlarini_getir(dokuman_id)
        else:
            kartlar_ham = database.tum_bilgi_kartlarini_getir(uid)
            
        conn = database.baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('SELECT ad_soyad, profil_resmi FROM kullanicilar WHERE id = ?', (uid,))
        user = cursor.fetchone()
        conn.close()

        kart_listesi = []
        for k in kartlar_ham:
            kart_listesi.append({
                "kart_id": k[0],
                "parca_no": k[1],
                "on_yuz": k[2],
                "arka_yuz": k[3],
                "dokuman_baslik": k[4]
            })

        return templates.TemplateResponse(request=request, name="bilgi_kartlari.html", 
                                        context={"kartlar": kart_listesi, "user": user})
    except Exception as e:
        print(f"🔥 Bilgi Kartları Yeni Rota Hatası: {e}")
        return RedirectResponse(url="/index")

@app.get("/soru-bankasi", response_class=HTMLResponse)
async def soru_bankasi_sayfasi(request: Request):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")

    try:
        conn = database.baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT icerikler.baslik, parca_ozetler.ozet_metni, icerikler.tarih, parca_ozetler.id
            FROM parca_ozetler 
            JOIN icerikler ON parca_ozetler.dokuman_id = icerikler.id 
            JOIN favori_sorular ON parca_ozetler.id = favori_sorular.soru_id
            WHERE favori_sorular.kullanici_id = ?
            ORDER BY favori_sorular.id DESC
        ''', (uid,))
        kayitli_sorular = cursor.fetchall()
        
        cursor.execute('SELECT ad_soyad, profil_resmi FROM kullanicilar WHERE id = ?', (uid,))
        user = cursor.fetchone()
        conn.close()
        return templates.TemplateResponse(request=request, name="soru_bankasi.html", context={"sorular": kayitli_sorular, "user": user})
    except:
        return templates.TemplateResponse(request=request, name="soru_bankasi.html", context={"sorular": [], "user": None})

@app.get("/ayarlar", response_class=HTMLResponse)
async def ayarlar_sayfasi(request: Request):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")
    
    try:
        conn = database.baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('SELECT ad_soyad, email, profil_resmi FROM kullanicilar WHERE id = ?', (uid,))
        user = cursor.fetchone()
        conn.close()
        return templates.TemplateResponse(request=request, name="ayarlar.html", context={"user": user})
    except:
        return RedirectResponse(url="/index")

# --- İŞLEM (POST) ROTALARI ---

@app.post("/kaydet-yap")
async def kaydet_yap(request: Request, paylasim_id: int = Form(...)):
    uid = get_user(request)
    if not uid: return {"status": "error"}
    conn = database.baglanti_kur()
    cursor = conn.cursor()
    cursor.execute('INSERT OR IGNORE INTO kaydedilenler_tablosu (kullanici_id, paylasim_id) VALUES (?, ?)', (uid, paylasim_id))
    conn.commit()
    conn.close()
    return {"status": "ok"}

@app.post("/yorum-yap")
async def yorum_yap(request: Request, paylasim_id: int = Form(...), yorum_metni: str = Form(...)):
    uid = get_user(request)
    if not uid: return {"status": "error"}
    conn = database.baglanti_kur()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO yorumlar (kullanici_id, paylasim_id, yorum_metni) VALUES (?, ?, ?)', 
                   (uid, paylasim_id, yorum_metni))
    conn.commit()
    conn.close()
    return {"status": "ok"}

@app.post("/paylas-yap")
async def paylas_yap(request: Request, tip: str = Form(...), ref_id: int = Form(...), aciklama: str = Form(...)):
    uid = get_user(request)
    if uid: database.akista_paylas(uid, tip, ref_id, aciklama)
    return RedirectResponse(url="/sosyal", status_code=303)

@app.post("/begeni-yap")
async def begeni_yap(request: Request, paylasim_id: int = Form(...)):
    uid = get_user(request)
    if uid: database.begeni_islem(uid, paylasim_id)
    return {"status": "ok"}

@app.post("/register-yap")
async def register_islem(ad_soyad: str = Form(...), email: str = Form(...), sifre: str = Form(...)):
    if database.kullanici_kaydet(ad_soyad, email, sifre):
        return RedirectResponse(url="/login", status_code=303)
    return {"hata": "Kayıt başarısız!"}

@app.post("/login-yap")
async def login_islem(request: Request, email: str = Form(...), sifre: str = Form(...)):
    user = database.kullanici_dogrula(email, sifre)
    if user:
        request.session["user_id"] = user[0]
        request.session["user_name"] = user[1]
        return RedirectResponse(url="/index", status_code=303)
    return RedirectResponse(url="/login?error=1", status_code=303)

@app.post("/profil-guncelle")
async def profil_guncelle(request: Request, ad_soyad: str = Form(...), email: str = Form(...), yeni_sifre: str = Form(None), profil_foto: UploadFile = File(None)):
    uid = get_user(request)
    if not uid: return RedirectResponse(url="/login")
    dosya_adi = None
    if profil_foto and profil_foto.filename != "":
        ext = os.path.splitext(profil_foto.filename)[1]
        dosya_adi = f"profile_{uid}{ext}"
        with open(os.path.join("static", dosya_adi), "wb") as buffer:
            shutil.copyfileobj(profil_foto.file, buffer)
    if database.kullanici_guncelle(uid, ad_soyad, email, yeni_sifre, dosya_adi):
        request.session["user_name"] = ad_soyad 
        return RedirectResponse(url="/ayarlar?success=1", status_code=303)
    return RedirectResponse(url="/ayarlar?error=1", status_code=303)

@app.post("/bankaya-isle")
async def bankaya_isle(request: Request, soru_id: int = Form(...), durum: str = Form(...)):
    uid = get_user(request)
    if uid:
        ekle_mi = True if durum == 'True' else False
        database.bankaya_ekle_cikar(uid, soru_id, ekle_mi)
    return {"status": "ok"}

@app.post("/sinav-kaydet")
async def sinav_kaydet(request: Request, icerik_id: int = Form(...), baslik: str = Form(...), 
                       dogru: int = Form(...), yanlis: int = Form(...), basari: float = Form(...)):
    uid = get_user(request)
    if uid: 
        database.sinav_sonuclari_kaydet(uid, icerik_id, baslik, dogru, yanlis, basari)
    return {"status": "ok"}

@app.post("/upload")
async def upload_pdf(request: Request, file: UploadFile = File(...)):
    uid = get_user(request)
    if not uid: return {"status": "error", "message": "Oturum süresi dolmuş."}
    
    try:
        dosya_yolu = os.path.join(UPLOAD_DIR, file.filename)
        with open(dosya_yolu, "wb") as buffer: 
            shutil.copyfileobj(file.file, buffer)
            
        dokuman_id = ai_engine.tum_pdfi_isle_ve_kaydet(dosya_yolu, file.filename, uid)
        
        if dokuman_id:
            return {"status": "ok", "icerik_id": dokuman_id}
        else:
            return {"status": "error", "message": "Dosya işlenemedi."}
            
    except Exception as e:
        print(f"🔥 HATA: {traceback.format_exc()}")
        return {"status": "error", "message": str(e)}

@app.post("/mesaj-gonder")
async def mesaj_gonder_islem(request: Request, alici_id: int = Form(...), mesaj_metni: str = Form(None), paylasim_tipi: str = Form('text'), paylasim_id: int = Form(None)):
    uid = get_user(request)
    if uid and database.mesaj_kaydet(uid, alici_id, mesaj_metni, paylasim_tipi, paylasim_id):
        return {"status": "ok"}
    return {"status": "error"}

@app.get("/mesajlari-getir/{karsi_kullanici_id}")
async def sohbet_gecmisi_getir(request: Request, karsi_kullanici_id: int):
    uid = get_user(request)
    if not uid: return {"status": "error"}
    mesajlar = database.mesajlari_getir(uid, karsi_kullanici_id)
    conn = database.baglanti_kur()
    cursor = conn.cursor()
    cursor.execute('SELECT ad_soyad, profil_resmi FROM kullanicilar WHERE id = ?', (karsi_kullanici_id,))
    karsi_kullanici = cursor.fetchone()
    conn.close()
    return {"status": "ok", "mesajlar": mesajlar, "karsi_kullanici": {"ad_soyad": karsi_kullanici[0], "profil_resmi": karsi_kullanici[1]} if karsi_kullanici else None}

@app.post("/ai-hoca-sor")
async def ai_hoca_sor(request: Request, soru: str = Form(...), oturum_id: int = Form(None), pdf_ids: str = Form(None)): 
    uid = get_user(request)
    if not uid: return {"status": "error", "cevap": "Oturum yok."}
    
    aktif_oturum = oturum_id
    if not aktif_oturum:
        baslik = soru[:30] + "..." if len(soru) > 30 else soru
        aktif_oturum = database.ai_oturum_olustur(uid, baslik)
    
    if aktif_oturum:
        database.ai_mesaj_kaydet(aktif_oturum, 'user', soru)

    if pdf_ids:
        id_listesi = [int(x.strip()) for x in pdf_ids.split(",") if x.strip()]
        birlesik_baglam = ""
        birlesik_basliklar = []
        
        conn = database.baglanti_kur()
        cursor = conn.cursor()
        
        for pid in id_listesi:
            cursor.execute('SELECT tam_ozet FROM final_ozetler WHERE dokuman_id = ?', (pid,))
            pdf_verisi = cursor.fetchone()
            cursor.execute('SELECT baslik FROM icerikler WHERE id = ?', (pid,))
            pdf_baslik = cursor.fetchone()
            
            if pdf_verisi:
                birlesik_baglam += f"\n--- [{pdf_baslik[0] if pdf_baslik else 'Döküman'}] İÇERİĞİ ---\n{pdf_verisi[0]}\n"
            if pdf_baslik:
                birlesik_basliklar.append(pdf_baslik[0])
                
        conn.close()

        if birlesik_baglam:
            baglamli_soru = f"""
            ÇOKLU DOKÜMAN BAĞLAMI:
            {birlesik_baglam}
            
            SEÇİLİ DOKÜMANLAR: {', '.join(birlesik_basliklar)}
            
            KURAL: Eğer öğrenci sınav veya test istiyorsa, SADECE '[SINAV_MODU]: Karma PDF Sınavı' yaz. 
            Doküman içeriklerini ham metin olarak asla sohbete dökme!
            
            ÖĞRENCİ SORUSU: {soru}
            """
            ai_cevabi = ai_engine.ai_hoca_cevapla(uid, baglamli_soru)
        else:
            ai_cevabi = ai_engine.ai_hoca_cevapla(uid, soru)
    else:
        ai_cevabi = ai_engine.ai_hoca_cevapla(uid, soru)
    
    if aktif_oturum:
        database.ai_mesaj_kaydet(aktif_oturum, 'ai', ai_cevabi)

    return {"status": "ok", "cevap": ai_cevabi, "oturum_id": aktif_oturum}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)