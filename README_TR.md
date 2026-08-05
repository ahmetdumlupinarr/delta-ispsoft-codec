# Delta ISPSoft Codec & Source Tool 🚀

![Python Version](https://img.shields.io/badge/python-3.9%2B-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Platform](https://img.shields.io/badge/platform-windows-lightgrey.svg)
![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)

[ [🇬🇧 English](README.md) | **Türkçe** ]

**Delta ISPSoft Codec**, korumasız Delta ISPSoft PLC proje konteynerlerini (`.isp` / `.bak`) ve kütüphane paketlerini (`.FBU`, `.MPU`, `.FCU`, `.CLU`) çözmek, kaynak kodlarına (POU ST kodları, değişkenler, konfigürasyonlar) dönüştürmek, versiyon kontrol sistemlerine (Git) uygun hale getirmek ve güvenle yeniden paketlemek için geliştirilmiş taşınabilir bir araç setidir.

---

> [!IMPORTANT]
> ### 🔒 Korumasız / Şifresiz Proje Şartı
> Bu araç **yalnızca korumasız ve şifresiz** Delta ISPSoft projelerini destekler.
> - **Şifreli veya kilitli kaynakları kırmaya çalışmaz ve desteklemez.**
> - ISPSoft içerisinden parola koruması koyulmamış `.isp` / `.bak` dosyalarını açık kaynak format yapısıyla çözümler ve yeniden paketler.
> - ISPSoft açıkken yapılan değişikliklerin kaybolmaması için işlem yapılmadan önce projenin kapalı olması gerekir.

---

## 🌟 Öne Çıkan Özellikler

- 📦 **Sıfır Harici Python Bağımlılığı**: Temel `.isp` çözme ve derleme işlemleri yalnızca Python standart kütüphanesi (`zlib`, `struct`, `re` vb.) kullanır.
- 🔄 **Kayıpsız Round-Trip Bütünlüğü**: Projenin orijinal kod sayfasını (örn. `CP1254`), satır sonlarını (`CRLF`/`LF`), CRC-32 değerini ve konteyner başlık yapısını otomatik tespit eder ve korur.
- 🎯 **POU Bazlı Doğrudan Güncelleme**: Tüm projeyi açıp kapatmadan tek bir POU'nun Structured Text (ST) kodunu veya yerel değişken tablosunu (`LOCAL_VAR`) güvenle yamar.
- 🛡️ **Güvenlik ve Bütünlük Doğrulaması**:
  - `NewISPSoft.exe` sürecini kontrol ederek açık proje üzerine çakışan yazımları engeller.
  - Yanlış veya bozuk başlık durumunda otomatik kardeş `.bak` başlığı kurtarması yapar.
  - Geçici dosyalar üzerinde CRC-32 ve DEFLATE doğrulaması yapmadan asıl dosyaya dokunmaz.
- 📦 **FBU / MPU / FCU / CLU Paket Desteği**: Geleneksel ZipCrypto kütüphane paketlerini çıkarır ve taşınabilir 7-Zip entegrasyonu ile yeniden paketler.

---

## 📁 Proje Yapısı

```text
ISPSoft_Codec_Paylasim/
├── README.md                          # Main project guide (English)
├── README_TR.md                       # Türkçe kullanım rehberi
├── LICENSE                            # MIT Lisans metni
├── requirements.txt                   # Bağımlılık bilgisi (Stdlib)
├── docs/
│   ├── ISPSoft_Codec_Decode_Guide.md  # Kapsamlı konteyner & bayt format rehberi (İngilizce)
│   └── ISPSoft_Codec_Decode_Rehberi.md# Kapsamlı konteyner & bayt format rehberi (Türkçe)
├── examples/
│   ├── POU_Kodu_Ornek.st              # Örnek Structured Text POU kodu
│   └── POU_Degiskenleri_Ornek.txt     # Örnek yerel değişken yapısı
├── scripts/
│   └── Ortam_Kontrolu.ps1             # Sistem, Python ve 7-Zip doğrulama betiği
├── tools/
│   ├── ispsoft_codec.py               # Ana inspect, extract, build ve bundle aracı
│   └── ispsoft_pou_patch.py           # Tekil POU güncelleme ve yamalama aracı
└── vendor/
    └── 7zip/                          # Taşınabilir 7-Zip bileşenleri (Paket build için)
```

---

## ⚡ Hızlı Başlangıç

### 1. Ortam Kontrolü

PowerShell terminalinizde ortamı ve bağımlılıkları kontrol edin:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Ortam_Kontrolu.ps1
```

### 2. Projeyi Salt Okunur İnceleme (`inspect`)

Projenin header yapısını, kod sayfasını ve POU listesini yazma yapmadan görün:

```powershell
python .\tools\ispsoft_codec.py inspect ".\girdi\proje.isp"
```

---

## 🛠️ Temel Kullanım Senaryoları

### Senaryo A: Kaynağa Çıkar → Düzenle → Yeniden Paketle

#### 1. Projeyi Kaynak Klasörüne Çıkarın
```powershell
python .\tools\ispsoft_codec.py extract `
  ".\girdi\proje.isp" `
  ".\calisma\proje-kaynagi"
```
Bu işlem sonrasında `pous/` altında `.st` ve `.vars.txt` dosyaları UTF-8 formatında oluşturulur.

#### 2. Kod veya Değişkenleri Düzenleyin
`pous/` klasöründeki kodları dilediğiniz kod editöründe (VS Code, Notepad++ vb.) düzenleyin.

#### 3. Yeni `.isp` Dosyasını Oluşturun
```powershell
python .\tools\ispsoft_codec.py build `
  ".\calisma\proje-kaynagi" `
  ".\cikti\proje-duzenlenmis.isp"
```

#### 4. Test İçin Yan Dosyalarla Paketleyin (`bundle`)
```powershell
python .\tools\ispsoft_codec.py bundle `
  ".\calisma\proje-kaynagi" `
  ".\cikti\test-projesi" `
  "test-projesi"
```

---

### Senaryo B: Tek Bir POU'yu Doğrudan Güncelleme (`pou_patch`)

Mevcut bir `.isp` projesindeki belirli bir POU'nun kodunu veya değişkenlerini doğrudan değiştirebilirsiniz:

**Yeni Çıktı Dosyası Oluşturarak:**
```powershell
python .\tools\ispsoft_pou_patch.py `
  ".\girdi\proje.isp" `
  --pou "OrnekFonksiyonBlogu" `
  --code ".\duzenleme\OrnekFonksiyonBlogu.st" `
  --vars ".\duzenleme\OrnekFonksiyonBlogu.vars.txt" `
  --output ".\cikti\proje-duzenlenmis.isp"
```

**Güvenli Yerinde (In-Place) Güncelleme:**
```powershell
python .\tools\ispsoft_pou_patch.py `
  ".\girdi\proje.isp" `
  --pou "OrnekFonksiyonBlogu" `
  --code ".\duzenleme\OrnekFonksiyonBlogu.st" `
  --in-place
```

---

### Senaryo C: FBU / MPU / FCU / CLU Paket İşlemleri

**Paket Çıkarma:**
```powershell
python .\tools\ispsoft_codec.py extract-package `
  ".\girdi\blok.FBU" `
  ".\calisma\blok-paketi"
```

**Paket Yeniden Oluşturma:**
```powershell
python .\tools\ispsoft_codec.py build-package `
  ".\calisma\blok-paketi" `
  ".\cikti\blok-duzenlenmis.FBU"
```

---

## 📖 Konteyner Bayt Formatı Özeti

Korumasız bir `.isp` dosyasında veriler başlığın arkasında raw DEFLATE olarak saklanır:

| Konum | Uzunluk | Açıklama |
|---|---:|---|
| `0x0000..0x00A3` | 164 bayt | ISPSoft Konteyner Başlığı |
| `0x00A4` | 2 bayt | Sıkıştırma Yöntemi (`8` = DEFLATE) |
| `0x00A6` | 4 bayt | Açılmış Kaynak Metnin CRC-32 Değeri |
| `0x00AA..EOF` | Değişken | Zlib Başlıksız Raw DEFLATE Akışı |

Detaylı format şeması, DEFLATE yapısı ve sürüm uyarısı çözümleri için [docs/ISPSoft_Codec_Decode_Rehberi.md](file:///docs/ISPSoft_Codec_Decode_Rehberi.md) dokümanını inceleyebilirsiniz.

---

## 🤝 Katkıda Bulunma

Katkılarınızı bekliyoruz! Hata bildirimleri, yeni özellik talepleri ve Pull Request'ler gönderebilirsiniz.

1. Bu repoyu Fork edin.
2. Yeni bir özellik dalı (branch) oluşturun (`git checkout -b feature/yeniozellik`).
3. Değişikliklerinizi commit edin (`git commit -m 'Yeni özellik eklendi'`).
4. Dalınızı push edin (`git push origin feature/yeniozellik`).
5. Bir Pull Request açın.

---

## 📜 Lisans

Bu proje [MIT Lisansı](LICENSE) altında lisanslanmıştır. Dahili taşınabilir 7-Zip bileşenleri kendi özgün lisansı (`vendor/7zip/License.txt`) kapsamındadır.
