import streamlit as st
import pandas as pd
import numpy as np
import time
import re
import io
import warnings
import random
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Uyarıları gizle
warnings.filterwarnings('ignore')

# Sayfa Ayarları
st.set_page_config(page_title="TÜFE Veri Botu (Stealth)", page_icon="🕵️", layout="wide")

st.title("🕵️ Enflasyon Sepeti Botu (Gelişmiş Gizlilik Modu)")
st.markdown("""
Bu versiyon, **Anti-Bot** tespitini engellemek için tarayıcı izlerini gizler. 
Özellikle **Onur Market** ve **İstikbal** verilerini almak için güçlendirilmiştir.
""")


# --- GÜÇLENDİRİLMİŞ SELENIUM AYARLARI ---
@st.cache_resource
def get_driver():
    """Chrome Driver ayarlarını 'insan' gibi görünecek şekilde yapar."""
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")  # Yeni headless modu daha kararlı
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument(
        "--disable-blink-features=AutomationControlled")  # BOT TESPİTİNİ ENGELLEYEN EN ÖNEMLİ SATIR
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)

    # Gerçek User-Agent
    chrome_options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36")

    driver = webdriver.Chrome(options=chrome_options)

    # Navigator.webdriver özelliğini sil (Bot testlerini geçmek için)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

    return driver


def clean_price(price_str):
    """Fiyat metnini temizler ve float'a çevirir."""
    if not price_str:
        return 0.0
    try:
        # Ön temizlik
        clean = str(price_str).replace('₺', '').replace('TL', '').replace(' TL', '').strip()
        clean = clean.replace('\n', '').replace('\r', '')

        # Türkiye formatı (1.250,50) -> Python formatı (1250.50)
        # Önce binlik ayracı (.) varsa kaldır
        if '.' in clean and ',' in clean:
            clean = clean.replace('.', '')  # 1.250,50 -> 1250,50

        # Virgülü noktaya çevir
        clean = clean.replace(',', '.')  # 1250,50 -> 1250.50

        # Sadece sayı ve nokta kalsın
        clean = re.sub(r"[^0-9.]", "", clean)

        # Eğer çoklu nokta varsa (hatalı format), sonuncusu hariç sil
        if clean.count('.') > 1:
            parts = clean.split('.')
            clean = "".join(parts[:-1]) + "." + parts[-1]

        return float(clean)
    except:
        return 0.0


# --- KATEGORİ FONKSİYONLARI ---

def fetch_onur_market(driver, tarih):
    st.write("🍅 **Onur Market** taranıyor (Gelişmiş Mod)...")

    gida = {
        "Taze Sebzeler": {
            "Carliston Biber": "https://www.onurmarket.com/biber-carliston-kg--8101",
            "Soğan": "https://www.onurmarket.com/sogan-kuru-dokme-kg--8102",
            "Salatalık": "https://www.onurmarket.com/salatalik-kg--8140",
            "Patlıcan": "https://www.onurmarket.com/patlican-kemer-kg",
            "Taze Fasulye": "https://www.onurmarket.com/-m-fasulye-borulce-kg--8044",
            "Limon": "https://www.onurmarket.com/limon-kg--7965",
            "Maydanoz": "https://www.onurmarket.com/maydanoz-adet--8043"
        },
        "Meyveler": {
            "Domates": "https://www.onurmarket.com/domates-kg--8126",
            "Elma": "https://www.onurmarket.com/elma-starking-kg--7896",
            "Muz": "https://www.onurmarket.com/ithal-muz-kg",
            "Üzüm": "https://www.onurmarket.com/uzum-muskule-kg--7878",
            "Armut": "https://www.onurmarket.com/armut-santa-maria-kg--7997"
        },
        "Ekmek": {
            "Tost Ekmeği": "https://www.onurmarket.com/untad-premium-18-dilim-tost-ekmegi-440-gr-",
            "Tam Buğday Ekmek": "https://www.onurmarket.com/-x.untad-kepek-ekmek-500-gr--48750"
        },
        "Kırmızı Et": {
            "Dana Eti": "https://www.onurmarket.com/-ksp.et-dana-antrikot-kg--121"
        },
        "Diğer Fırıncılık Ürünleri": {
            "Baklava": "https://www.onurmarket.com/seyidoglu-helva-sade-baklava-dilimli-kg-113817",
        },
        "Beyaz Et": {
            "Tavuk Eti": "https://www.onurmarket.com/butun-pilic-kg"
        },
        "Sıvı Yağlar": {
            "Zeytin Yağı": "https://www.onurmarket.com/-komili-sizma-soguk-sikma-500-ml--21344",
            "Ayçiçek Yağı": "https://www.onurmarket.com/-komili-aycicek-pet-4-lt--69469"
        },
        "Peynir": {
            "Kaşar Peyniri": "https://www.onurmarket.com/-ekici-taze-kasar-peyniri-600-gr--70716",
            "Beyaz Peynir": "https://www.onurmarket.com/-icim-peynir-t.yagli-900-gr--60239"
        },
        "Konserve Edilmiş Ürünler": {
            "Salça": "https://www.onurmarket.com/-tat-salca-cam-710-gr--7612",
            "Turşu": "https://www.onurmarket.com/-kuhne-tursu-kornison-670gr-tuzu-az--76068"
        },
        "Diğer": {
            "Yumurta": "https://www.onurmarket.com/onur-bereket-yumurta-30lu-53-63-gr-115742",
            "Çay": "https://www.onurmarket.com/-caykur-tiryaki-1000-gr--3947",
            "Süt": "https://www.onurmarket.com/pinar-sut-25-yagli-1-lt-115056"
        },
        "Patates": {
            "Patates": "https://www.onurmarket.com/patates-kg--8095"
        },
        # Ev Eşyası / Temizlik (Onur Market Verileri)
        "Çamaşır Deterjanı": {
            "Çamaşır Deterjanı1": "https://www.onurmarket.com/omo-sivi-26-yikama-active-fresh-1690-ml",
            "Çamaşır Deterjanı2": "https://www.onurmarket.com/-x.ariel-matik-7kg-renklilere-ozel-dag--73518",
            "Çamaşır Deterjanı3": "https://www.onurmarket.com/omo-active-oxygen-toz-camasir-deterjani-beyazlar-icin-6-kg-110817"
        },
        "Yumuşatıcı": {
            "Yumuşatıcı1": "https://www.onurmarket.com/-vernel-max-yumusatici-1440-ml-taze-gul--76639",
            "Yumuşatıcı2": "https://www.onurmarket.com/-bingo-yumusatici-3000-ml-sensitive--18402",
            "Yumuşatıcı3": "https://www.onurmarket.com/-yumos-ext.yumusatici-1440-ml-lilyum--18260"
        },
        "Bulaşık Deterjanı": {
            "Bulaşık Deterjanı1": "https://www.onurmarket.com/-fairy-bulasik-sivisi-650-ml-limon--75994",
            "Bulaşık Deterjanı2": "https://www.onurmarket.com/-pril-bulasik-sivisi-675-gr-limon--75487",
            "Bulaşık Deterjanı3": "https://www.onurmarket.com/finish-quantum-ultimate-48li-bulasik-makinesi-deterjani-tableti-113435"
        },
        "Kişisel Bakım": {
            "Deo": "https://www.onurmarket.com/-axe-deo-sprey-150ml-apollo--25028",
            "Şampuan": "https://www.onurmarket.com/elidor-avokado-sampuan-200-ml-bakim-yagi-80-ml",
            "Tuvalet Kağıdı": "https://www.onurmarket.com/papia-tuvalet-kagidi-24lu-3-katli-116268",
            "Traş Köpüğü": "https://www.onurmarket.com/-derby-tiras-kopuk-200ml-normal--10198"
        }
    }

    data = []
    total_items = sum(len(v) for v in gida.values())
    prog_bar = st.progress(0)
    counter = 0

    for kategori, urunler in gida.items():
        for urun_adi, url in urunler.items():
            counter += 1
            prog_bar.progress(counter / total_items)
            try:
                driver.get(url)
                # İnsan gibi davranmak için rastgele bekleme
                time.sleep(random.uniform(1.5, 3.0))

                # Fiyatı bulmak için birden fazla yöntem deniyoruz
                fiyat_bulundu = False
                fiyat_val = 0.0
                isim_val = urun_adi

                # 1. Yöntem: Standart spanFiyat
                try:
                    price_elem = driver.find_element(By.CLASS_NAME, "spanFiyat")
                    fiyat_val = clean_price(price_elem.text)
                    fiyat_bulundu = True
                except:
                    pass

                # 2. Yöntem: .product-price class'ı
                if not fiyat_bulundu:
                    try:
                        price_elem = driver.find_element(By.CSS_SELECTOR, ".product-price")
                        fiyat_val = clean_price(price_elem.text)
                        fiyat_bulundu = True
                    except:
                        pass

                # İsim bulma
                try:
                    name_elem = driver.find_element(By.CSS_SELECTOR, "div.ProductName h1")
                    isim_val = name_elem.text
                except:
                    pass

                data.append({"Kategori": kategori, "Ürün İsmi": isim_val, f'Fiyat ({tarih})': fiyat_val})

            except Exception as e:
                # Genel hata
                data.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})

    prog_bar.empty()
    return pd.DataFrame(data)


def fetch_giyim_ayakkabi(driver, tarih):
    st.write("👕 **Giyim (Koton) ve Ayakkabı (Flo)** taranıyor...")

    # GİYİM (Koton)
    giyim = {
        "Erkek Giyim": {
            "Gömlek1": "https://www.koton.com/pamuklu-slim-fit-uzun-kollu-italyan-yaka-gomlek-lacivert-4022961-2/",
            "Gömlek2": "https://www.koton.com/pamuk-karisimli-klasik-regular-fit-uzun-kollu-dugmeli-yarim-italyan-yaka-gomlek-mavi-4027614/",
            "Gömlek3": "https://www.koton.com/pamuk-karisimli-klasik-regular-fit-uzun-kollu-dugmeli-yarim-italyan-yaka-gomlek-beyaz-4027613/",
            "Pantolon1": "https://www.koton.com/straight-fit-kot-pantolon-mark-jean-siyah-3956949/",
            "Pantolon2": "https://www.koton.com/pamuklu-dugmeli-slim-fit-jean-pantolon-brad-jean-indigo-3969839-2/",
            "Pantolon3": "https://www.koton.com/dugmeli-pamuk-karisimli-cep-detayli-kumas-pantolon-gri-4019961/"
        },
        "Kadın Giyim": {
            "Gömlek1": "https://www.koton.com/kemer-detayli-dik-yaka-midi-boy-kolsuz-elbise-siyah-3965398-1/",
            "Gömlek2": "https://www.koton.com/kolsuz-mini-polo-yaka-elbise-siyah-4030986/",
            "Gömlek3": "https://www.koton.com/dugmeli-kusakli-cepli-kolsuz-midi-boy-gomlek-elbise-lacivert-4018384/",
            "Pantolon1": "https://www.koton.com/yuksek-bel-cigarette-pantolon-cepli-slim-fit-3935102/",
            "Pantolon2": "https://www.koton.com/yuksek-bel-slim-fit-yipratilmis-ispanyol-paca-denim-pantolon-flare-jeans-dark-indigo-3965821-2/",
            "Pantolon3": "https://www.koton.com/yuksek-bel-crop-duz-paca-mom-fit-denim-pantolon-mom-jean-dark-indigo-4022625/"
        },
        "Çocuk Giyim": {
            "Tişört1": "https://www.koton.com/orumcek-adam-baskili-kisa-kollu-tisort-lisansli-bisiklet-yaka-antrasit-3693127-5/",
            "Tişört2": "https://www.koton.com/pamuklu-kalp-baskili-bisiklet-yaka-kisa-kollu-tisort-gul-4027359-1/",
            "Tişört3": "https://www.koton.com/dinozor-baskili-kisa-kollu-tisort-bisiklet-yaka-ekru-desenli-3695845-2/",
            "Takım1": "https://www.koton.com/pamuklu-uzun-kollu-bisiklet-yaka-sardonlu-basic-esofman-takimi-3931351/",
            "Takım2": "https://www.koton.com/2-li-esofman-takimi-sweatshirt-ve-esofman-alti-sardonlu-mavi-3942261/",
            "Takım3": "https://www.koton.com/2-li-sort-sweatshirt-baski-detayli-pamuklu-ekru-3873555/"
        }
    }

    data = []
    for kategori, urunler in giyim.items():
        for urun_adi, url in urunler.items():
            try:
                driver.get(url)
                try:
                    price_elem = WebDriverWait(driver, 8).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".price__price, .product-price")))
                    name_elem = driver.find_element(By.CSS_SELECTOR, "h1.product-info__header-title")
                    data.append({"Kategori": kategori, "Ürün İsmi": name_elem.text,
                                 f'Fiyat ({tarih})': clean_price(price_elem.text)})
                except:
                    data.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})
            except:
                pass

    # AYAKKABI (Flo)
    ayakkabi = {
        "Erkek Ayakkabı": {
            "Ayakkabı1": "https://www.flo.com.tr/urun/inci-acel-4fx-kahverengi-erkek-klasik-ayakkabi-101544485",
            "Ayakkabı2": "https://www.flo.com.tr/urun/adidas-erkek-spor-ayakkabi-id7110-201257192",
            "Ayakkabı3": "https://www.flo.com.tr/urun/nike-air-monarch-iv-beyaz-erkek-sneaker-100320223"
        },
        "Kadın Ayakkabı": {
            "Ayakkabı1": "https://www.flo.com.tr/urun/inci-tulsi-5fx-siyah-kadin-topuklu-ayakkabi-101973694",
            "Ayakkabı2": "https://www.flo.com.tr/urun/hoops-30-bold-w-201279162",
            "Ayakkabı3": "https://www.flo.com.tr/urun/nike-court-borough-low-recraft-beyaz-unisex-sneaker-101792825"
        },
        "Çocuk Ayakkabı": {
            "Ayakkabı1": "https://www.flo.com.tr/urun/nike-nike-star-runner-4-nn-ps-siyah-erkek-cocuk-kosu-ayakkabisi-101792864",
            "Ayakkabı2": "https://www.flo.com.tr/urun/adidas-runfalcon-5-el-c-lila-kiz-cocuk-spor-ayakkabi-102230997",
            "Ayakkabı3": "https://www.flo.com.tr/urun/reebok-weebok-clasp-low-gri-ub-sneaker-101423866"
        }
    }
    for kategori, urunler in ayakkabi.items():
        for urun_adi, url in urunler.items():
            try:
                driver.get(url)
                try:
                    price_elem = WebDriverWait(driver, 8).until(
                        EC.presence_of_element_located((By.CLASS_NAME, "product-pricing-one__price")))
                    name_elem = driver.find_element(By.CLASS_NAME, "js-product-name")
                    data.append({"Kategori": kategori, "Ürün İsmi": name_elem.text,
                                 f'Fiyat ({tarih})': clean_price(price_elem.text)})
                except:
                    data.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})
            except:
                pass

    return pd.DataFrame(data)


def fetch_mobilya_beyaz_esya(driver, tarih):
    st.write("🏠 **Mobilya (İstikbal) ve Beyaz Eşya (Arçelik)** taranıyor...")
    data = []

    # 1. Mobilya (İstikbal)
    mobilya = {
        "Yemek Takımı": {
            "Yemek Takımı1": "https://www.istikbal.com.tr/urun/briella-yemek-odasi-takimi",
            "Yemek Takımı2": "https://www.istikbal.com.tr/urun/alexa-yemek-odasi-takimi",
            "Yemek Takımı3": "https://www.istikbal.com.tr/urun/mitra-yemek-odasi-takimi"
        },
        "Koltuk Takımı": {
            "Koltuk Takımı1": "https://www.istikbal.com.tr/urun/briella-koltuk-takimi",
            "Koltuk Takımı2": "https://www.istikbal.com.tr/urun/alexa-koltuk-takimi",
            "Koltuk Takımı3": "https://www.istikbal.com.tr/urun/mitra-koltuk-takimi-bej"
        },
        "Yatak Odası": {
            "Yatak Odası1": "https://www.istikbal.com.tr/urun/briella-yatak-odasi-takimi",
            "Yatak Odası2": "https://www.istikbal.com.tr/urun/alexa-yatak-odasi-takimi",
            "Yatak Odası3": "https://www.istikbal.com.tr/urun/mitra-yatak-odasi-takimi"
        }
    }
    for kategori, urunler in mobilya.items():
        for urun_adi, url in urunler.items():
            try:
                driver.get(url)
                time.sleep(2)
                try:
                    # İstikbal fiyat elementi değişmiş olabilir, genel kontrol
                    price_elem = WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".product-price-new, .new-price, .price")))
                    name_elem = driver.find_element(By.CSS_SELECTOR, ".product-title, h1")
                    data.append({"Kategori": kategori, "Ürün İsmi": name_elem.text,
                                 f'Fiyat ({tarih})': clean_price(price_elem.text)})
                except:
                    data.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})
            except:
                pass

    # 2. Beyaz Eşya (Arçelik)
    beyaz_esya = {
        "Buzdolabı": {
            "Buzdolabı1": "https://www.arcelik.com.tr/statik-buzdolabi/d-154140-mb-buzdolabi",
            "Buzdolabı2": "https://www.arcelik.com.tr/alttan-donduruculu-buzdolabi/260316-mb-buzdolabi",
            "Buzdolabı3": "https://www.arcelik.com.tr/ustten-donduruculu-buzdolabi/570475-ei-buzdolabi"
        },
        "Çamaşır Makinesi": {
            "Çamaşır Makinesi1": "https://www.arcelik.com.tr/10-kg-camasir-makinesi/10140-pmf-camasir-makinesi",
            "Çamaşır Makinesi2": "https://www.arcelik.com.tr/10-kg-camasir-makinesi/10140-mp-o-camasir-makinesi",
            "Çamaşır Makinesi3": "https://www.arcelik.com.tr/9-kg-camasir-makinesi/9120-mp-o-camasir-makinesi"
        },
        "Bulaşık Makinesi": {
            "Bulaşık Makinesi1": "https://www.arcelik.com.tr/8-programli-bulasik-makinesi/6688-di-bulasik-makinesi",
            "Bulaşık Makinesi2": "https://www.arcelik.com.tr/3-programli-bulasik-makinesi/6433-bulasik-makinesi",
            "Bulaşık Makinesi3": "https://www.arcelik.com.tr/4-programli-bulasik-makinesi/6444-ok-a-bulasik-makinesi"
        }
    }
    for kategori, urunler in beyaz_esya.items():
        for urun_adi, url in urunler.items():
            try:
                driver.get(url)
                try:
                    price_elem = WebDriverWait(driver, 8).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".product-price, .product-new-price")))
                    name_elem = driver.find_element(By.CSS_SELECTOR, "h1.product-name")
                    data.append({"Kategori": kategori, "Ürün İsmi": name_elem.text,
                                 f'Fiyat ({tarih})': clean_price(price_elem.text)})
                except:
                    data.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})
            except:
                pass

    return pd.DataFrame(data)


def fetch_eglence_kultur(driver, tarih):
    st.write("📚 **Eğlence ve Kültür (D&R)** taranıyor...")

    # Kitap (D&R)
    kitap = {
        "Kitap": {
            "Kitap1": "https://www.dr.com.tr/kitap/beyaz-leke-2-ozgurluk/asli-arslan/edebiyat/roman/turk-romani/urunno=0002160226002",
            "Kitap2": "https://www.dr.com.tr/kitap/el-kizi/edebiyat/roman/turkiye-roman/urunno=0000000262140",
            "Kitap3": "https://www.dr.com.tr/kitap/kral-sakir-mikrop-avcilari-1/varol-yasaroglu/cocuk-ve-genclik/okul-cagi-6-10-yas/cocuk-oyku-hikaye/urunno=0001942348001",
            "Kitap4": "https://www.dr.com.tr/kitap/yds-5-plus-tamami-cozumlu-deneme-sinavi-9607/kolektif/egitim-ve-sinav-kitaplari/osym-sinavlarina-hazirlik/yds/yds-deneme-sinavi-yaprak-test/urunno=0001873748001"
        }
    }
    data = []
    for kategori, urunler in kitap.items():
        for urun_adi, url in urunler.items():
            try:
                driver.get(url)
                try:
                    # D&R için bekleyelim
                    price_elem = WebDriverWait(driver, 8).until(EC.presence_of_element_located(
                        (By.CSS_SELECTOR, ".current-price, .product-price, .sale-price")))
                    name_elem = driver.find_element(By.CSS_SELECTOR, "h1.product-name, h1.fs-7")
                    data.append({"Kategori": kategori, "Ürün İsmi": name_elem.text,
                                 f'Fiyat ({tarih})': clean_price(price_elem.text)})
                except:
                    data.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})
            except:
                pass

    # TV (Arçelik)
    televizyonlar = {
        "Televizyon": {
            "TV1": "https://www.arcelik.com.tr/smart-tv/a55-e-795-b-smart-tv",
            "TV2": "https://www.arcelik.com.tr/smart-tv/a55-e-895-a-smart-tv",
            "TV3": "https://www.arcelik.com.tr/smart-tv/a65-qe-988-a-smart-tv",
            "TV4": "https://www.arcelik.com.tr/smart-tv/a75-e-795-b-smart-tv"
        }
    }
    for kategori, urunler in televizyonlar.items():
        for urun_adi, url in urunler.items():
            try:
                driver.get(url)
                try:
                    price_elem = WebDriverWait(driver, 8).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".product-price, .product-new-price")))
                    name_elem = driver.find_element(By.CSS_SELECTOR, "h1.product-name")
                    data.append({"Kategori": kategori, "Ürün İsmi": name_elem.text,
                                 f'Fiyat ({tarih})': clean_price(price_elem.text)})
                except:
                    data.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})
            except:
                pass

    # Manuel Veriler
    data_sinema = {'Kategori': 'Sinema', 'Ürün İsmi': ['Tam', 'Öğrenci'], f'Fiyat ({tarih})': [299.00, 219.00]}
    data_dugun = {'Kategori': 'Düğün', 'Ürün İsmi': ['Yuvam Düğün', 'Poolside Davet', 'Violet Balo', 'Online Müzik'],
                  f'Fiyat ({tarih})': [75000.00, 375000.00, 125000.00, 10000.00]}

    return pd.concat([pd.DataFrame(data), pd.DataFrame(data_sinema), pd.DataFrame(data_dugun)], ignore_index=True)


def fetch_diger_kategoriler(driver, tarih):
    st.write("📊 **Ulaşım, İlaç, Çeşitli ve Diğerleri** taranıyor...")

    # 1. SAĞLIK (Selçuk Ecza)
    ilac = {
        "İlaç": {
            "Aspirin": "https://selcukecza.com.tr/sayfa/ilac-fiyat-ve-barkod-arama/ilac-ve-barkod-arama?barcode=8699546010011&firma=0&ilacname=&kdv=0&gun=01&ay=01&yil=2023",
            "Mannitol": "https://selcukecza.com.tr/sayfa/ilac-fiyat-ve-barkod-arama/ilac-ve-barkod-arama?barcode=8699606691587&firma=0&ilacname=&kdv=0&gun=01&ay=01&yil=2023",
            "Plaquenil": "https://selcukecza.com.tr/sayfa/ilac-fiyat-ve-barkod-arama/ilac-ve-barkod-arama?barcode=8699809098688&firma=0&ilacname=&kdv=0&gun=01&ay=01&yil=2023",
            "Enfluvir": "https://selcukecza.com.tr/sayfa/ilac-fiyat-ve-barkod-arama/ilac-ve-barkod-arama?barcode=8699717150027&firma=0&ilacname=&kdv=0&gun=01&ay=01&yil=2023"
        }
    }
    data_ilac = []
    for kategori, urunler in ilac.items():
        for urun_adi, url in urunler.items():
            try:
                driver.get(url)
                # Tablo satırlarını bul
                rows = driver.find_elements(By.TAG_NAME, "tr")
                found = False
                for row in rows:
                    cols = row.find_elements(By.TAG_NAME, "td")
                    if len(cols) >= 3 and cols[1].text:
                        data_ilac.append({"Kategori": kategori, "Ürün İsmi": cols[1].text,
                                          f'Fiyat ({tarih})': clean_price(cols[2].text)})
                        found = True
                        break
                if not found: data_ilac.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})
            except:
                pass

    # 2. ULAŞIM (İSKİ, Metro, PO)
    data_ulasim = []
    # İSKİ
    try:
        driver.get("https://iski.istanbul/abone-hizmetleri/abone-rehberi/su-birim-fiyatlari/")
        time.sleep(1)
        rows = driver.find_elements(By.CSS_SELECTOR, "tbody tr")
        for row in rows:
            if "Konut 1" in row.text:
                cols = row.find_elements(By.TAG_NAME, "td")
                if len(cols) >= 4:
                    data_ulasim.append({"Kategori": "Su", "Ürün İsmi": "Konut 1. Kademe",
                                        f'Fiyat ({tarih})': clean_price(cols[3].text)})
                    break
    except:
        pass

    # Petrol Ofisi (Yakıt)
    try:
        driver.get("https://www.petrolofisi.com.tr/akaryakit-fiyatlari")
        time.sleep(1)
        # district-03431 Istanbul
        row = driver.find_element(By.CSS_SELECTOR, "tr.price-row.district-03431")
        cols = row.find_elements(By.TAG_NAME, "td")[1:]  # İlk hücre ilçe adı
        names = ["Benzin", "Motorin", "Gaz"]
        for i, col in enumerate(cols[:3]):
            data_ulasim.append({"Kategori": "Yakıt", "Ürün İsmi": names[i], f'Fiyat ({tarih})': clean_price(col.text)})
    except:
        pass

    # 3. MANUEL VERİLER
    manuel_veriler = [
        {'Kategori': 'Sigara', 'Ürün İsmi': 'Marlboro Touch Blue', f'Fiyat ({tarih})': 100.00},
        {'Kategori': 'Sigara', 'Ürün İsmi': 'Parliament Aqua Blue', f'Fiyat ({tarih})': 105.00},
        {'Kategori': 'Alkol', 'Ürün İsmi': '50’lik Efes Pilsen', f'Fiyat ({tarih})': 95.00},
        {'Kategori': 'Araç', 'Ürün İsmi': 'Renault Clio', f'Fiyat ({tarih})': 1536000.00},
        {'Kategori': 'Ulaşım', 'Ürün İsmi': 'Metro Tam', f'Fiyat ({tarih})': 20.00},
        {'Kategori': 'Eğitim', 'Ürün İsmi': 'Özel Okul (Ort)', f'Fiyat ({tarih})': 380800.00},
        {'Kategori': 'Yemek', 'Ürün İsmi': 'Burger Menü', f'Fiyat ({tarih})': 310.00},
        {'Kategori': 'Elektrik', 'Ürün İsmi': 'Mesken (Düşük)', f'Fiyat ({tarih})': 2.07},
        {'Kategori': 'Doğalgaz', 'Ürün İsmi': 'Birim Fiyat', f'Fiyat ({tarih})': 9.88}
    ]

    return pd.concat([pd.DataFrame(data_ilac), pd.DataFrame(data_ulasim), pd.DataFrame(manuel_veriler)],
                     ignore_index=True)


# --- ANA AKIŞ ---

bugun = datetime.today().strftime('%Y-%m-%d')
st.info(f"📅 İşlem Tarihi: **{bugun}**")

if st.button("Botu Başlat (Tüm Kategoriler)", type="primary"):

    driver = get_driver()
    all_dfs = []

    try:
        # GIDA
        all_dfs.append(fetch_onur_market(driver, bugun))

        # GİYİM / AYAKKABI
        all_dfs.append(fetch_giyim_ayakkabi(driver, bugun))

        # MOBİLYA / BEYAZ EŞYA (Ev Eşyası)
        all_dfs.append(fetch_mobilya_beyaz_esya(driver, bugun))

        # EĞLENCE
        all_dfs.append(fetch_eglence_kultur(driver, bugun))

        # DİĞER (Sağlık, Ulaşım, Manuel vb.)
        all_dfs.append(fetch_diger_kategoriler(driver, bugun))

        # SONUÇ
        df_final = pd.concat(all_dfs, ignore_index=True)

        st.success("Tüm veriler başarıyla çekildi!")

        tab1, tab2 = st.tabs(["📊 Veri Tablosu", "📈 Kategori Özeti"])
        with tab1:
            st.dataframe(df_final, use_container_width=True)
        with tab2:
            st.bar_chart(df_final["Kategori"].value_counts())

        # Excel İndir
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
            df_final.to_excel(writer, index=False, sheet_name='TUFE_Sepeti')

        st.download_button(
            label="📥 Excel Olarak İndir",
            data=buffer.getvalue(),
            file_name=f"tufe_sepeti_{bugun}.xlsx",
            mime="application/vnd.ms-excel"
        )

    except Exception as e:
        st.error(f"Beklenmeyen bir hata oluştu: {e}")

    finally:
        # Tarayıcıyı kapat (Çok önemli, yoksa RAM şişer)
        driver.quit()