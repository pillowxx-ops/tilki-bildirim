# 🔔 Tilki Bildirimi

Claude Code uzun bir işi bitirdiğinde **telefonuna haber veren** küçük bir hook.
Bilgisayarın başından kalktıysan tilki, Claude'un son cevabının kısa bir özetini telefonuna gönderir:

> **🦊 Tilki: İşim bitti!**
> 📁 proje-klasoru
> Testlerin hepsi geçti, değişiklikleri GitHub'a gönderdim…

## Özellikler
- Sadece **bilgisayar başında değilken** gönderir (son klavye/fare hareketinden bu yana
  `bosta_dakika` dakika geçtiyse). Başındaysan telefonun boşuna titremez
- Mesaj: proje klasörünün adı ve son cevabın Markdown'dan arındırılmış, ~280 karakterlik özeti
- Kanallar: [ntfy](https://ntfy.sh) (ücretsiz, hesap gerektirmez) ya da WhatsApp ([CallMeBot](https://www.callmebot.com/))
- Claude Code'u **asla bekletmez veya bozmaz:** bir hata olursa log'a yazar ve sessizce çıkar
- Yalnızca Python standart kütüphanesini kullanır, ek paket gerekmez

## Kurulum (Windows)
1. Klasörü `%USERPROFILE%\.claude\tilki-bildirim` konumuna koy.
2. `ayarlar.ornek.json` dosyasını `ayarlar.json` adıyla kopyala ve doldur.
   - **ntfy:** telefonuna ntfy uygulamasını kur, `ntfy_kanal` ile aynı adlı kanala abone ol.
     Kanal adı herkese açıktır ve şifre yerine geçer; **tahmin edilmesi zor** bir ad seç.
   - **WhatsApp:** CallMeBot'tan API anahtarı al, `kanal` değerini `"whatsapp"` yap.
3. `%USERPROFILE%\.claude\settings.json` içine Stop hook'unu ekle:
   ```json
   "hooks": {
     "Stop": [
       { "hooks": [ { "type": "command",
                      "command": "py -3 \"%USERPROFILE%/.claude/tilki-bildirim/tilki_bildirim.py\"",
                      "timeout": 20 } ] }
     ]
   }
   ```
   (`%USERPROFILE%` yerine kendi kullanıcı klasörünün tam yolunu yazman gerekebilir.)
4. Dene:
   ```powershell
   py -3 tilki_bildirim.py --test   # telefona test bildirimi gönderir
   py -3 tilki_bildirim.py --dry    # göndermeden ne göndereceğini ve boşta kalma süresini gösterir
   ```

## Ayarlar (`ayarlar.json`)
| Anahtar | Açıklama |
|---|---|
| `acik` | `false` yapınca bildirimler durur |
| `kanal` | `"ntfy"` veya `"whatsapp"` |
| `bosta_dakika` | Kaç dakika hareketsizlikten sonra bildirim gönderilsin |
| `oncelik` | ntfy bildirim önceliği (1–5) |
| `ntfy_sunucu`, `ntfy_kanal` | ntfy sunucusu ve kanal adı |
| `whatsapp.telefon`, `whatsapp.apikey` | CallMeBot bilgileri |

`ayarlar.json` ve `tilki_bildirim.log` kişisel bilgi içerdiği için depoya eklenmez.

> Bu proje Anthropic'in resmi bir ürünü değildir; kişisel bir hobi projesidir.
