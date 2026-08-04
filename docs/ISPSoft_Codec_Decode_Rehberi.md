# Delta ISPSoft Codec, Decode ve Düzenleme Rehberi

Bu belge, korumasız Delta ISPSoft proje dosyalarının başka bilgisayarlarda ve
farklı proje adlarıyla incelenmesi, kaynak koda dönüştürülmesi, düzenlenmesi ve
yeniden paketlenmesi için hazırlanmıştır.

Yöntem, ISPSoft 3.x ailesinden alınmış korumasız dosyalarda doğrulanmıştır.
Farklı sürümlerde format alanları değişebileceğinden araç önce yapıyı doğrular;
tanımadığı bir dosyaya tahminle yazmaz.

## 1. Gereksinimler

Standart `.isp` ve `.bak` işlemleri için:

- Windows
- Python 3.9 veya daha yeni bir Python 3 sürümü
- Bu paket içindeki `tools/ispsoft_codec.py`
- Doğrudan POU değiştirmek için isteğe bağlı
  `tools/ispsoft_pou_patch.py`

Python dışı paket kurulumu gerekmez; araçlar yalnızca Python standart
kütüphanesini kullanır.

FBU/MPU/FCU/CLU paketlerini **yeniden oluşturmak** için 7-Zip gerekir. Paylaşım
paketi, gereken taşınabilir 7-Zip bileşenlerini kendi lisans metniyle birlikte
`vendor/7zip` altında içerir.

## 2. Paylaşım paketinin yapısı

```text
ISPSoft_Codec_Paylasim/
├─ README.md
├─ requirements.txt
├─ docs/
│  └─ ISPSoft_Codec_Decode_Rehberi.md
├─ examples/
│  ├─ POU_Kodu_Ornek.st
│  └─ POU_Degiskenleri_Ornek.txt
├─ scripts/
│  └─ Ortam_Kontrolu.ps1
├─ tools/
│  ├─ ispsoft_codec.py
│  └─ ispsoft_pou_patch.py
└─ vendor/
   └─ 7zip/
      ├─ 7z.exe
      ├─ 7z.dll
      └─ License.txt
```

Paket herhangi bir konuma kopyalanabilir. Komutlar paket kökünde PowerShell
açıldığı varsayılarak göreli yollarla verilmiştir.

## 3. `.isp` konteyner biçimi

Korumasız ve desteklenen `.isp` dosyasında kaynak metin şifreli değildir.
Kaynak, vendor başlığının arkasında raw DEFLATE olarak saklanır.

| Konum | Uzunluk | İçerik |
|---|---:|---|
| `0x0000..0x00A3` | 164 bayt | ISPSoft konteyner başlığı |
| `0x00A4` | 2 bayt | Little-endian yöntem; beklenen değer `8` |
| `0x00A6` | 4 bayt | Açılmış kaynak metnin CRC-32 değeri |
| `0x00AA..EOF` | Değişken | Zlib başlıksız raw DEFLATE akışı |

Doğrulanan başlık alanları:

| Ofset | Tür | Anlam |
|---|---|---|
| `0x0C` | `uint32 LE` | Dosya/sürüm alanı |
| `0x10` | `uint32 LE` | Format/uyumluluk alanı |
| `0x7C` | `uint32 LE` | Açılmış kaynak bayt uzunluğu |
| `0x94` | `uint32 LE` | `len(file) - 0xA4` |
| `0x98` | `uint32 LE` | Veri tanımlayıcı ofseti; beklenen `0xA4` |

Raw DEFLATE açma:

```python
source = zlib.decompress(data[0xAA:], wbits=-15)
```

Raw DEFLATE oluşturma:

```python
compressor = zlib.compressobj(
    level=9,
    method=zlib.DEFLATED,
    wbits=-15,
    memLevel=9,
)
compressed = compressor.compress(source) + compressor.flush()
```

Kaynak kodlama, proje metnindeki `Active_CodePage=<numara>` satırından okunur.
Türkçe projelerde çoğunlukla `cp1254` görülür; araç bunu sabit varsaymak yerine
dosyadan tespit eder. Mevcut satır sonu da korunur.

## 4. ISPSoft açıkken dosyaya yazmayın

ISPSoft proje açıkken:

1. Açık oturum daha sonra kaydederken dışarıdan yapılan değişikliği geri ezebilir.
2. Uygulama, `.isp` başlığındaki `4..31` bayt aralığına kullanıcı/yol bilgisi
   içeren bir kilit overlay'i yazabilir.
3. Overlay, `0x0C` ve `0x10` sürüm alanlarını kapatarak yeniden oluşturulan
   dosyada sürüm uyarısına yol açabilir.

Kontrol:

```powershell
Get-CimInstance Win32_Process -Filter "Name='NewISPSoft.exe'"
```

Sonuç varsa önce proje kapatılmalıdır. `ispsoft_pou_patch.py`, Windows üzerinde
bu süreci ayrıca kontrol eder ve ISPSoft açıkken yerinde yazmayı reddeder.

### Sürüm yükseltme uyarısı

Şu uyarı çoğunlukla bozuk veya açık-dosya overlay'li başlık kullanıldığını
gösterir:

```text
Please upgrade your ISPSoft, this version can not open the file normally!
```

Araç, geçerli sürüm alanları görmezse aynı ada sahip kardeş `.bak` dosyasındaki
temiz başlığı kullanır. Kardeş yedek örneği:

```text
proje.isp
proje.bak
```

Her iki başlık da geçersizse işlem durur.

## 5. Kaynak metin ve POU yapısı

Kaynak XML'e benzer, fakat tam XML değildir:

```text
<POU>
P_Name=OrnekFonksiyonBlogu
P_type=1
P_Lang=4
...
<LOCAL_VAR>
<VAR>
...
</VAR>
</LOCAL_VAR>
<IL_ST_CODE>
...
</IL_ST_CODE>
</POU>
```

`P_Name`, XML etiketi değildir. POU adı şu biçimde aranmalıdır:

```python
for match in re.finditer(r"<POU>.*?</POU>", text, flags=re.S):
    block = match.group(0)
    if re.search(r"(?m)^P_Name=OrnekFonksiyonBlogu\s*$", block):
        ...
```

Her hedef POU için eşleşme sayısı tam `1` olmalıdır.

Yerel değişken kaynak biçimi:

```text
{
sayac : INT :=  [@@] {VAR}
(*

*)
}
{
ortalama : LREAL :=  [@@] {VAR}
(*

*)
}
```

IEC 61131-3 tarafında 64 bit çift duyarlıklı gerçek sayı için `LREAL`
kullanılır. Türler karıştırılıyorsa açık dönüşüm yapılmalıdır:

```iecst
ortalama := (ortalama + INT_TO_LREAL(sayac)) / 2.0;
```

## 6. Ortamı kontrol etme

Paket kökünde:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Ortam_Kontrolu.ps1
```

Betik Python sürümünü, codec dosyalarını, ISPSoft sürecini ve paket içindeki
veya sistemdeki 7-Zip kurulumunu raporlar.

## 7. Bir `.isp` dosyasını inceleme

```powershell
python .\tools\ispsoft_codec.py inspect ".\girdi\proje.isp"
```

Başarılı inceleme şu bilgileri verir:

- Konteyner ve açılmış kaynak uzunluğu
- Tespit edilen kodlama
- Kaynak SHA-256 değeri
- POU adları, türleri ve dilleri

`inspect` yazma işlemi yapmaz.

## 8. Önerilen çalışma: extract → edit → build

### Kaynağı çıkar

Çalışma alanı boş veya yeni olmalıdır:

```powershell
python .\tools\ispsoft_codec.py extract `
  ".\girdi\proje.isp" `
  ".\calisma\proje-kaynagi"
```

Oluşan yapı:

```text
proje-kaynagi/
├─ manifest.json
├─ project-source.txt
├─ _internal/
│  ├─ original_header.bin
│  └─ original_source.bin
├─ pous/
│  ├─ POU_Adi.st
│  └─ POU_Adi.vars.txt
├─ sections/
└─ data-types/
```

Dosyaların görevleri:

- `pous/*.st`: POU Structured Text kodu
- `pous/*.vars.txt`: Aynı POU'nun yerel değişken bölümü
- `sections/*.txt`: Proje, task, global ve sistem bölümleri
- `data-types/*.st`: Kullanıcı veri tipleri
- `project-source.txt`: Tam kaynağın salt referans görünümü
- `_internal/*`: Round-trip için gereken orijinal iskelet; elle değiştirilmez
- `manifest.json`: Kodlama, satır sonu ve dosya eşlemeleri

`project-source.txt` doğrudan build girdisi değildir.

### Düzenle

İlgili `.st` ve `.vars.txt` dosyaları UTF-8 olarak düzenlenir. Codec bunları
projenin özgün kod sayfasına ve satır sonuna geri dönüştürür.

### Yeni `.isp` oluştur

```powershell
python .\tools\ispsoft_codec.py build `
  ".\calisma\proje-kaynagi" `
  ".\cikti\proje-duzenlenmis.isp"
```

`build`, manifestteki özgün giriş `.isp` dosyasının üzerine yazmayı reddeder.

### Yan dosyalarıyla test klasörü oluştur

```powershell
python .\tools\ispsoft_codec.py bundle `
  ".\calisma\proje-kaynagi" `
  ".\cikti\test-projesi" `
  "test-projesi"
```

Kopyalanabilen yan dosyalar:

```text
.dlhw  .etg  .ex  .hw  .hwc  .ini  .inivals  .tag
```

Derlenmiş/önbellek niteliğindeki `.ipc` kopyalanmaz. Proje ISPSoft içinde
yeniden derlenmelidir.

## 9. Doğrudan bir POU'yu güncelleme

`ispsoft_pou_patch.py`, mevcut bir POU'nun kodunu ve/veya yerel değişken
bölümünü başka bir metin dosyasından alıp günceller.

Önce mevcut projeyi extract ederek düzenlenecek POU'nun dosyalarını elde etmek
en güvenli yöntemdir. İlgili `.st` ve `.vars.txt` dosyaları düzenlendikten sonra:

### Yeni çıktı dosyası üret

```powershell
python .\tools\ispsoft_pou_patch.py `
  ".\girdi\proje.isp" `
  --pou "OrnekFonksiyonBlogu" `
  --code ".\duzenleme\OrnekFonksiyonBlogu.st" `
  --vars ".\duzenleme\OrnekFonksiyonBlogu.vars.txt" `
  --output ".\cikti\proje-duzenlenmis.isp"
```

### Aynı `.isp` dosyasını yerinde güncelle

Önceden kullanıcı tarafından alınmış bir yedek bulunmalı ve ISPSoft kapalı
olmalıdır:

```powershell
python .\tools\ispsoft_pou_patch.py `
  ".\girdi\proje.isp" `
  --pou "OrnekFonksiyonBlogu" `
  --code ".\duzenleme\OrnekFonksiyonBlogu.st" `
  --vars ".\duzenleme\OrnekFonksiyonBlogu.vars.txt" `
  --in-place
```

`--code` veya `--vars` seçeneklerinden en az biri verilmelidir. İkisini aynı
anda vermek zorunlu değildir.

Yerinde işlem:

- ISPSoft sürecini kontrol eder.
- Girdiyi tam olarak doğrular.
- Temiz başlık seçer.
- Geçici dosyayı aynı klasörde oluşturup doğrular.
- Başarılı doğrulamadan sonra atomik olarak hedefin yerine geçirir.
- Başarısızlıkta hedef dosyayı değiştirmez.
- Başarıdan sonra kalıcı ek dosya bırakmaz.

## 10. İdempotent otomatik değişiklikler

Kod içine küçük otomatik eklemeler yapılacaksa betik tekrar çalıştırıldığında
aynı satırı ikinci kez eklememelidir.

Önerilen düzen:

1. Eklenecek satırın eski birebir kopyalarını hedef POU'dan kaldır.
2. Tekil bir referans satırı belirle.
3. Referansın önüne veya arkasına yalnızca bir kez ekle.
4. Aynı değişkenin eski `{ ... }` bloğunu kaldırıp bir kez ekle.
5. Yazımdan sonra `count(...) == 1` ve sıra kontrolleri yap.

Örnek:

```python
new_line = "ortalama := (ortalama + INT_TO_LREAL(sayac)) / 2.0;"
anchor = "sayac := sayac + 1;"

pou = re.sub(
    r"(?m)^[ \t]*" + re.escape(new_line) + r"[ \t]*\r?\n?",
    "",
    pou,
)

if pou.count(anchor) != 1:
    raise RuntimeError("Referans satırı tekil değil")

pou = pou.replace(anchor, anchor + "\r\n" + new_line, 1)
```

## 11. Türkçe karakterler ve PowerShell

PowerShell here-string içeriği `python -` komutuna pipe edildiğinde ortam
kodlaması bazı Türkçe karakterleri `?` işaretine çevirebilir.

Inline Python'da ASCII dışı metin Unicode kaçışlarıyla yazılabilir:

```python
comment = (
    "//T\u00fcrk\u00e7e yorum: "
    "\u0130\u00e7erik do\u011fruland\u0131."
)
```

Önemli kod noktaları:

```text
İ = U+0130
ı = U+0131
ç = U+00E7
ğ = U+011F
ö = U+00F6
ş = U+015F
ü = U+00FC
```

Yazım sonrası gerçek metin ve hedef kod sayfasındaki baytları doğrulayın:

```python
encoded = comment.encode(detected_encoding)
assert encoded.decode(detected_encoding) == comment
```

## 12. Yazım sonrası zorunlu kontroller

- Dosya `0xAA` bayttan uzun.
- `uint16 @ 0xA4 == 8`.
- `uint32 @ 0x94 == len(file) - 0xA4`.
- `uint32 @ 0x98 == 0xA4`.
- `0xAA` sonrası veri `wbits=-15` ile açılıyor.
- `uint32 @ 0xA6 == crc32(uncompressed_source)`.
- `uint32 @ 0x7C`, açılmış kaynak uzunluğuyla eşleşiyor.
- Kaynak, tespit edilen kod sayfasıyla kayıpsız çözülebiliyor.
- Özgün satır sonu korunuyor.
- Sürüm alanları temiz başlıkla aynı.
- Hedef POU tam bir kez bulunuyor.
- Yapılan değişiklik tam bir kez bulunuyor.
- Önceden var olan kullanıcı kodu korunuyor.
- Yerinde işlemden sonra kalıcı geçici dosya kalmıyor.

## 13. FBU / MPU / FCU / CLU paketleri

Çıkarma:

```powershell
python .\tools\ispsoft_codec.py extract-package `
  ".\girdi\blok.FBU" `
  ".\calisma\blok-paketi"
```

Yeniden oluşturma:

```powershell
python .\tools\ispsoft_codec.py build-package `
  ".\calisma\blok-paketi" `
  ".\cikti\blok-duzenlenmis.FBU"
```

Bu paketlerde:

- Vendor prefix arkasında ZIP bulunur.
- ZIP başlangıcı `PK\x03\x04` imzasıyla tespit edilir.
- ISPSoft 3.x uyumluluğu için geleneksel ZipCrypto kullanılır.
- Yeniden oluşturma sırasında 7-Zip gerekir.

FBU/MPU/FCU/CLU paket yöntemi, `.isp` raw DEFLATE yönteminden farklıdır.

## 14. Sınırlar

- Araç yalnızca korumasız ve tanınan konteyner düzenindeki dosyaları destekler.
- Şifreli/korumalı kaynakları kırmaya çalışmaz.
- Var olan POU kodu ve yerel değişkenleri düzenlenebilir.
- Global/project/task/system/motion bölümleri düzenlenebilir.
- Var olan DUT içerikleri düzenlenebilir.
- Yeni POU ekleme ve POU silme otomatik değildir.
- PLC'ye yükleme araçların parçası değildir.
- Farklı ISPSoft sürümünde alanlar uyuşmazsa işlem durdurulmalı, format yeniden
  incelenmelidir.

## 15. Önerilen son kontrol

1. Güncellenen `.isp` dosyasını ISPSoft'ta açın.
2. Değiştirilen POU ve değişken tablosunu görsel olarak kontrol edin.
3. Projeyi yeniden derleyin.
4. Derleyici hata ve uyarılarını çözün.
5. Mümkünse çevrimdışı test veya simülasyon yapın.
6. PLC'ye yüklemeyi ayrı, kontrollü bir işlem olarak gerçekleştirin.

Özet akış:

```text
ISPSoft kapalı
    ↓
Dosya yapısını doğrula
    ↓
Raw DEFLATE aç
    ↓
Kod sayfasını tespit et
    ↓
POU/section düzenle
    ↓
Özgün kodlama ve satır sonuyla kodla
    ↓
Temiz başlık + raw DEFLATE + CRC/uzunluklar
    ↓
Round-trip doğrula
    ↓
ISPSoft'ta aç ve derle
```
