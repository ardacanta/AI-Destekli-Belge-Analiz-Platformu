import sqlite3
import hashlib

def baglanti_kur():
    """SQLite veritabanına bağlantı açar."""
    conn = sqlite3.connect('ai_soru_bankasi.db')
    return conn

def tablolari_olustur():
    """Tüm tabloları oluşturur ve günceller."""
    conn = baglanti_kur()
    cursor = conn.cursor()

    # 1. KULLANICILAR TABLOSU
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS kullanicilar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad_soyad TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            sifre TEXT NOT NULL,
            bolum TEXT,
            profil_resmi TEXT DEFAULT 'default_user.png',
            rol TEXT DEFAULT 'ogrenci',
            kayit_tarihi DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 2. TÜM TABLOLARIN LİSTESİ
    tables = [
        # 🔥 İÇERİKLER (MD_ICERIK VE HASH KONTROLÜ İLE)
        '''CREATE TABLE IF NOT EXISTS icerikler (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            sahip_id INTEGER, 
            baslik TEXT, 
            dosya_yolu TEXT, 
            icerik_tipi TEXT,
            dosya_hash TEXT UNIQUE, 
            md_icerik LONGTEXT,
            tarih DATETIME DEFAULT CURRENT_TIMESTAMP, 
            indirme_sayisi INTEGER DEFAULT 0, 
            FOREIGN KEY (sahip_id) REFERENCES kullanicilar (id))''',
        
        # Akış Paylaşımlarını Beğenme
        '''CREATE TABLE IF NOT EXISTS begeniler (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            kullanici_id INTEGER, 
            paylasim_id INTEGER, 
            tarih DATETIME DEFAULT CURRENT_TIMESTAMP, 
            FOREIGN KEY (kullanici_id) REFERENCES kullanicilar (id), 
            FOREIGN KEY (paylasim_id) REFERENCES akis_paylasimlari (id))''',
        
        # Parça ve Final Özetler
        '''CREATE TABLE IF NOT EXISTS parca_ozetler (id INTEGER PRIMARY KEY AUTOINCREMENT, dokuman_id INTEGER, parca_no INTEGER, ozet_metni TEXT, FOREIGN KEY (dokuman_id) REFERENCES icerikler (id))''',
        '''CREATE TABLE IF NOT EXISTS final_ozetler (id INTEGER PRIMARY KEY AUTOINCREMENT, dokuman_id INTEGER, tam_ozet TEXT, FOREIGN KEY (dokuman_id) REFERENCES icerikler (id))''',
        
        # Sınav Sonuçları
        '''CREATE TABLE IF NOT EXISTS sinav_sonuclari (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            kullanici_id INTEGER, 
            icerik_id INTEGER, 
            sinav_basligi TEXT, 
            dogru_sayisi INTEGER, 
            yanlis_sayisi INTEGER, 
            basari_orani REAL, 
            tarih DATETIME DEFAULT CURRENT_TIMESTAMP, 
            FOREIGN KEY (kullanici_id) REFERENCES kullanicilar (id), 
            FOREIGN KEY (icerik_id) REFERENCES icerikler (id))''',
        
        # Güvenlik ve Giriş Kayıtları
        '''CREATE TABLE IF NOT EXISTS giris_kayitlari (id INTEGER PRIMARY KEY AUTOINCREMENT, kullanici_id INTEGER, ip_adresi TEXT, cihaz_bilgisi TEXT, giris_zamani DATETIME DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (kullanici_id) REFERENCES kullanicilar (id))''',
        
        # 🔥 SOSYAL AKIŞ PAYLAŞIMLARI
        '''CREATE TABLE IF NOT EXISTS akis_paylasimlari (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            kullanici_id INTEGER, 
            paylasim_tipi TEXT, 
            referans_id INTEGER, 
            aciklama TEXT, 
            tarih DATETIME DEFAULT CURRENT_TIMESTAMP, 
            FOREIGN KEY (kullanici_id) REFERENCES kullanicilar (id))''',

        # YORUMLAR
        '''CREATE TABLE IF NOT EXISTS yorumlar (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            kullanici_id INTEGER, 
            paylasim_id INTEGER, 
            yorum_metni TEXT NOT NULL, 
            tarih DATETIME DEFAULT CURRENT_TIMESTAMP, 
            FOREIGN KEY (kullanici_id) REFERENCES kullanicilar (id), 
            FOREIGN KEY (paylasim_id) REFERENCES akis_paylasimlari (id))''',
            
        # FAVORİ SORULAR (Soru Bankam)
        '''CREATE TABLE IF NOT EXISTS favori_sorular (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            kullanici_id INTEGER, 
            soru_id INTEGER, 
            UNIQUE(kullanici_id, soru_id))''',

        # KAYDEDİLENLER TABLOSU
        '''CREATE TABLE IF NOT EXISTS kaydedilenler_tablosu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_id INTEGER,
            paylasim_id INTEGER,
            tarih DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(kullanici_id, paylasim_id),
            FOREIGN KEY (kullanici_id) REFERENCES kullanicilar (id),
            FOREIGN KEY (paylasim_id) REFERENCES akis_paylasimlari (id))''',
            
        # BİREBİR SOHBET VE MESAJLAŞMA TABLOSU
        '''CREATE TABLE IF NOT EXISTS mesajlar (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            gonderen_id INTEGER, 
            alici_id INTEGER, 
            mesaj_metni TEXT,
            paylasim_tipi TEXT, 
            paylasim_id INTEGER, 
            okundu_mu BOOLEAN DEFAULT FALSE,
            tarih DATETIME DEFAULT CURRENT_TIMESTAMP, 
            FOREIGN KEY (gonderen_id) REFERENCES kullanicilar (id),
            FOREIGN KEY (alici_id) REFERENCES kullanicilar (id))''',
            
        # 🔥 AI HOCA SOHBET OTURUMLARI
        '''CREATE TABLE IF NOT EXISTS ai_sohbet_oturumlar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_id INTEGER,
            baslik TEXT,
            tarih DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (kullanici_id) REFERENCES kullanicilar (id)
        )''',
        
        # 🔥 AI HOCA SOHBET MESAJLARI
        '''CREATE TABLE IF NOT EXISTS ai_sohbet_mesajlar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            oturum_id INTEGER,
            rol TEXT, 
            mesaj TEXT,
            tarih DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (oturum_id) REFERENCES ai_sohbet_oturumlar (id) ON DELETE CASCADE
        )''',

        # 🔥 YENİ ENTEGRASYON: ARDA'NIN FORMÜLLÜ YAPAY ZEKA BİLGİ KARTLARI TABLOSU
        '''CREATE TABLE IF NOT EXISTS bilgi_kartlari (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dokuman_id INTEGER,
            kart_no INTEGER,
            on_yuz TEXT,
            arka_yuz TEXT,
            FOREIGN KEY (dokuman_id) REFERENCES icerikler (id) ON DELETE CASCADE
        )'''
    ]
    
    for table_sql in tables:
        cursor.execute(table_sql)

    conn.commit()
    conn.close()
    print("✅ Veritabanı Mimarisi (Dinamik Bilgi Kartlarıyla) Hazır!")

# --- KULLANICI İŞLEMLERİ ---
def kullanici_kaydet(ad_soyad, email, sifre):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO kullanicilar (ad_soyad, email, sifre, profil_resmi) VALUES (?, ?, ?, ?)', (ad_soyad, email, sifre, 'default_user.png'))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Kayıt Hatası: {e}")
        return False

def kullanici_dogrula(email, sifre):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM kullanicilar WHERE email = ? AND sifre = ?', (email, sifre))
        user = cursor.fetchone()
        conn.close()
        return user
    except Exception as e:
        print(f"❌ Doğrulama Hatası: {e}")
        return None

def kullanici_guncelle(uid, ad_soyad, email, yeni_sifre=None, profil_resmi=None):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('UPDATE kullanicilar SET ad_soyad = ?, email = ? WHERE id = ?', (ad_soyad, email, uid))
        if yeni_sifre and yeni_sifre.strip() != "":
            cursor.execute('UPDATE kullanicilar SET sifre = ? WHERE id = ?', (yeni_sifre, uid))
        if profil_resmi:
            cursor.execute('UPDATE kullanicilar SET profil_resmi = ? WHERE id = ?', (profil_resmi, uid))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Güncelleme Hatası: {e}")
        return False

# --- İÇERİK VE ANALİZ İŞLEMLERİ ---
def icerik_kaydet(sahip_id, baslik, dosya_yolu, md_icerik, dosya_hash, icerik_tipi='pdf'):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM icerikler WHERE dosya_hash = ?', (dosya_hash,))
        var_mi = cursor.fetchone()
        if var_mi:
            print("⚠️ Bu dosya zaten sistemde mevcut.")
            conn.close()
            return var_mi[0]
        cursor.execute('''
            INSERT INTO icerikler (sahip_id, baslik, dosya_yolu, icerik_tipi, dosya_hash, md_icerik) 
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (sahip_id, baslik, dosya_yolu, icerik_tipi, dosya_hash, md_icerik))
        son_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return son_id
    except Exception as e:
        print(f"❌ İçerik Kayıt Hatası: {e}")
        return None

def ozet_kaydet(dokuman_id, parca_no, ozet_metni):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO parca_ozetler (dokuman_id, parca_no, ozet_metni) VALUES (?, ?, ?)', (dokuman_id, parca_no, ozet_metni))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Özet Kayıt Hatası: {e}")
        return False

def final_ozet_kaydet(dokuman_id, tam_ozet):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('INSERT OR REPLACE INTO final_ozetler (dokuman_id, tam_ozet) VALUES (?, ?)', (dokuman_id, tam_ozet))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Final Özet Kayıt Hatası: {e}")
        return False

def sinav_sonuclari_kaydet(kullanici_id, icerik_id, sinav_basligi, dogru, yanlis, basari):
    conn = None
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''INSERT INTO sinav_sonuclari 
            (kullanici_id, icerik_id, sinav_basligi, dogru_sayisi, yanlis_sayisi, basari_orani) 
            VALUES (?, ?, ?, ?, ?, ?)''', (kullanici_id, icerik_id, sinav_basligi, dogru, yanlis, basari))
        conn.commit()
        return True
    except Exception as e:
        print(f"❌ Sınav Kayıt Hatası: {e}")
        return False
    finally:
        if conn: conn.close()

def bankaya_ekle_cikar(kullanici_id, soru_id, ekle_mi):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        if ekle_mi: 
            cursor.execute('INSERT OR IGNORE INTO favori_sorular (kullanici_id, soru_id) VALUES (?, ?)', (kullanici_id, soru_id))
        else: 
            cursor.execute('DELETE FROM favori_sorular WHERE kullanici_id = ? AND soru_id = ?', (kullanici_id, soru_id))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"❌ Soru Bankası Hatası: {e}")

# --- SOSYAL AKIŞ İŞLEMLERİ ---
def akista_paylas(uid, tip, ref_id, aciklama):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO akis_paylasimlari (kullanici_id, paylasim_tipi, referans_id, aciklama)
            VALUES (?, ?, ?, ?)
        ''', (uid, tip, ref_id, aciklama))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Paylaşım Hatası: {e}")
        return False

def begeni_islem(uid, paylasim_id):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM begeniler WHERE kullanici_id = ? AND paylasim_id = ?', (uid, paylasim_id))
        var_mi = cursor.fetchone()
        if var_mi:
            cursor.execute('DELETE FROM begeniler WHERE kullanici_id = ? AND paylasim_id = ?', (uid, paylasim_id))
        else:
            cursor.execute('INSERT INTO begeniler (kullanici_id, paylasim_id) VALUES (?, ?)', (uid, paylasim_id))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Beğeni Hatası: {e}")
        return False

# --- ÖĞRENCİLER ARASI MESAJLAŞMA İŞLEMLERİ ---
def mesaj_kaydet(gonderen_id, alici_id, mesaj_metni, paylasim_tipi='text', paylasim_id=None):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO mesajlar (gonderen_id, alici_id, mesaj_metni, paylasim_tipi, paylasim_id) 
            VALUES (?, ?, ?, ?, ?)
        ''', (gonderen_id, alici_id, mesaj_metni, paylasim_tipi, paylasim_id))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Mesaj Kayıt Hatası: {e}")
        return False

def mesajlari_getir(kullanici_id, diger_kullanici_id):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, gonderen_id, alici_id, mesaj_metni, paylasim_tipi, paylasim_id, tarih 
            FROM mesajlar 
            WHERE (gonderen_id = ? AND alici_id = ?) OR (gonderen_id = ? AND alici_id = ?)
            ORDER BY tarih ASC
        ''', (kullanici_id, diger_kullanici_id, diger_kullanici_id, kullanici_id))
        mesajlar = cursor.fetchall()
        conn.close()
        return mesajlar
    except Exception as e:
        print(f"❌ Mesaj Getirme Hatası: {e}")
        return []

# --- AI HOCA SOHBET OTURUMLARI ---
def ai_oturum_olustur(kullanici_id, baslik):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO ai_sohbet_oturumlar (kullanici_id, baslik) VALUES (?, ?)', (kullanici_id, baslik))
        oturum_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return oturum_id
    except Exception as e:
        print(f"❌ AI Oturum Oluşturma Hatası: {e}")
        return None

def ai_oturum_listesi_getir(kullanici_id):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('SELECT id, baslik, tarih FROM ai_sohbet_oturumlar WHERE kullanici_id = ? ORDER BY tarih DESC', (kullanici_id,))
        oturumlar = cursor.fetchall()
        conn.close()
        return oturumlar
    except Exception as e:
        print(f"❌ AI Oturumları Getirme Hatası: {e}")
        return []

def ai_mesaj_kaydet(oturum_id, rol, mesaj_metni):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO ai_sohbet_mesajlar (oturum_id, rol, mesaj) VALUES (?, ?, ?)', (oturum_id, rol, mesaj_metni))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ AI Mesaj Kayıt Hatası: {e}")
        return False

def ai_mesajlari_getir(oturum_id):
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('SELECT rol, mesaj, tarih FROM ai_sohbet_mesajlar WHERE oturum_id = ? ORDER BY id ASC', (oturum_id,))
        mesajlar = cursor.fetchall()
        conn.close()
        return mesajlar
    except Exception as e:
        print(f"❌ AI Mesaj Geçmişi Getirme Hatası: {e}")
        return []

def ai_oturum_sil(oturum_id):
    conn = baglanti_kur()
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM ai_sohbet_mesajlar WHERE oturum_id = ?', (oturum_id,))
        cursor.execute('DELETE FROM ai_sohbet_oturumlar WHERE id = ?', (oturum_id,))
        conn.commit()
        print(f"🗑️ Oturum {oturum_id} tamamen silindi.")
    except Exception as e:
        print(f"❌ Silme hatası: {e}")
        conn.rollback()
    finally:
        conn.close()

# ==============================================================================
# 🔥 YENİ: DİNAMİK BİLGİ KARTLARI (FLASHCARD) VERİTABANI İŞLEMLERİ
# ==============================================================================

def bilgi_karti_kaydet(dokuman_id, kart_no, on_yuz, arka_yuz):
    """Yapay zekanın canlı ürettiği bilgi kartlarını yeni tabloya kaydeder."""
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO bilgi_kartlari (dokuman_id, kart_no, on_yuz, arka_yuz) 
            VALUES (?, ?, ?, ?)
        ''', (dokuman_id, kart_no, on_yuz, arka_yuz))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Bilgi Kartı Kayıt Hatası: {e}")
        return False

def dokuman_bilgi_kartlarini_getir(dokuman_id):
    """Belirli bir dokümana ait yapay zeka tarafından üretilmiş dinamik kartları getirir."""
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT bk.id, bk.kart_no, bk.on_yuz, bk.arka_yuz, i.baslik 
            FROM bilgi_kartlari bk
            JOIN icerikler i ON bk.dokuman_id = i.id
            WHERE bk.dokuman_id = ?
            ORDER BY bk.kart_no ASC
        ''', (dokuman_id,))
        kartlar = cursor.fetchall()
        conn.close()
        return kartlar
    except Exception as e:
        print(f"❌ Bilgi Kartlarını Getirme Hatası: {e}")
        return []

def tum_bilgi_kartlarini_getir(kullanici_id):
    """Kullanıcının tüm dökümanlarına ait yapay zeka bilgi kartlarını listeler."""
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT bk.id, bk.kart_no, bk.on_yuz, bk.arka_yuz, i.baslik 
            FROM bilgi_kartlari bk
            JOIN icerikler i ON bk.dokuman_id = i.id
            WHERE i.sahip_id = ?
            ORDER BY i.tarih DESC, bk.kart_no ASC
        ''', (kullanici_id,))
        kartlar = cursor.fetchall()
        conn.close()
        return kartlar
    except Exception as e:
        print(f"❌ Tüm Bilgi Kartlarını Çekme Hatası: {e}")
        return []

# ==============================================================================
# 🔥 SOHBET İÇİ ATAÇ PAYLAŞIMLARI İÇİN VERİ ALTYAPISI FONKSİYONLARI
# ==============================================================================

def kullanici_gecmis_ozetlerini_getir(kullanici_id):
    """Kullanıcının ürettiği ve paylaşıma hazır final özet listesini çeker."""
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT f.id, i.baslik, i.tarih 
            FROM final_ozetler f
            JOIN icerikler i ON f.dokuman_id = i.id
            WHERE i.sahip_id = ?
            ORDER BY i.tarih DESC
        ''', (kullanici_id,))
        ozetler = cursor.fetchall()
        conn.close()
        return ozetler
    except Exception as e:
        print(f"❌ Geçmiş Özet Çekme Hatası: {e}")
        return []

def kullanici_gecmis_pdflerini_getir(kullanici_id):
    """Kullanıcının yüklediği orijinal döküman listesini çeker."""
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, baslik, tarih FROM icerikler 
            WHERE sahip_id = ? AND baslik NOT LIKE '%[Kaydedilen]%'
            ORDER BY tarih DESC
        ''', (kullanici_id,))
        pdfler = cursor.fetchall()
        conn.close()
        return pdfler
    except Exception as e:
        print(f"❌ Geçmiş PDF Çekme Hatası: {e}")
        return []

def kullanici_gecmis_sinavlarini_getir(kullanici_id):
    """Kullanıcının bitirdiği deneme sınav sonuç geçmişini çeker."""
    try:
        conn = baglanti_kur()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, sinav_basligi, dogru_sayisi, yanlis_sayisi, basari_orani, tarih 
            FROM sinav_sonuclari 
            WHERE kullanici_id = ?
            ORDER BY tarih DESC
        ''', (kullanici_id,))
        sinavlar = cursor.fetchall()
        conn.close()
        return sinavlar
    except Exception as e:
        print(f"❌ Geçmiş Sınav Çekme Hatası: {e}")
        return []

if __name__ == "__main__":
    tablolari_olustur()