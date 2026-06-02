# Akıllı Hassas Tarım İzleme Sistemi (WSN Tabanlı)

Bu proje, kablosuz sensör ağları (WSN) kullanarak tarım alanlarında toprak nemi, sıcaklık, düğüm pil durumu ve veri iletimini izleyen bir hassas tarım simülasyonudur. Sunumdaki WSN düğümü, yıldız/mesh topolojisi, enerji kısıtı, LoRa haberleşmesi ve hassas sulama konuları Pygame ile görselleştirilmiştir.

## Proje Özellikleri

- Tarla üzerine yerleştirilmiş çoklu sensör düğümleri
- Toprak nemi ve sıcaklık değişimi simülasyonu
- LoRa gateway üzerinden veri toplama
- Yıldız ve mesh topoloji arasında geçiş
- Deep sleep mantığı ile enerji tasarrufu
- Düşük nem algılandığında otomatik hassas sulama
- Paket iletimi, pil durumu, kuru bölge sayısı ve su tasarrufu göstergeleri

## Kullanılan Teknolojiler

- Python 3
- Pygame

## Kurulum

```bash
pip install -r requirements.txt
```

## Çalıştırma

```bash
python akilli_tarim_wsn.py
```

## Kontroller

- `T`: Yıldız / mesh topoloji değiştirir
- `D`: Deep sleep enerji tasarrufunu açar veya kapatır
- `I`: Otomatik sulamayı açar veya kapatır
- `TAB`: Panelde incelenen düğümü değiştirir
- `R`: Simülasyonu sıfırlar
- `ESC`: Çıkış

## Sunumdaki Kavramların Projedeki Karşılığı

| Sunum Kavramı | Simülasyondaki Karşılığı |
| --- | --- |
| Algılayıcı birimi | Toprak nemi ve sıcaklık değeri üreten sensör düğümleri |
| İşleme birimi | Her düğümün sulama ve veri gönderme kararları |
| Haberleşme birimi | LoRa gateway ve hareketli veri paketleri |
| Güç ünitesi | Pil yüzdesi ve deep sleep tüketim farkı |
| Yıldız topolojisi | Tüm düğümlerin doğrudan gateway'e veri göndermesi |
| Mesh topolojisi | Düğümlerin uygun yakın düğüm üzerinden veri aktarması |
| Hassas sulama | Sadece nemi düşük bölgelerin sulanması |

## Sistem Mantığı

Her sensör düğümü belirli aralıklarla çevresel veri üretir. Düğüm aktif durumdaysa ölçüm paketini gateway'e gönderir. Mesh modunda bazı düğümler veriyi en uygun yakın düğüm üzerinden aktarabilir. Deep sleep açık olduğunda düğümler zaman zaman uyku moduna geçer ve pil tüketimi azalır. Toprak nemi eşik değerin altına düşen bölgelerde otomatik sulama başlatılır.

## Geliştirme Fikirleri

- Ölçüm kayıtları CSV/JSON dosyasına aktarılabilir.
- Gerçek ESP32 veya STM32 tabanlı donanım kodu eklenebilir.
- MQTT veya HTTP ile bulut panel bağlantısı kurulabilir.
- Edge AI ile yerel hastalık/kuraklık tahmini yapılabilir.
- Harita üzerinde gerçek koordinat ve arazi parsel bilgisi kullanılabilir.

## Hazırlayan

Mahmut Can Uysal  
21370031029
