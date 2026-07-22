# Cloud Engineer Agent - Otomatik Sunucu Yönetim Sistemi

Bu uygulama, VDS/VPS sunucularınızı otomatik olarak yöneten tam kapsamlı bir Cloud Engineer agent'ıdır.

## Özellikler

### 🔍 Sağlık İzleme
- CPU kullanımı takibi
- Bellek (RAM) kullanımı izleme
- Disk doluluk oranı kontrolü
- Ağ trafiği izleme (gelen/giden)
- Sistem uptime ve load average takibi

### 🛡️ Güvenlik Kontrolleri
- Başarısız SSH giriş denemeleri tespiti
- Root SSH erişimi kontrolü
- Güvenlik açıkları taraması

### 🔧 Otomatik Bakım
- **Sistem Temizliği**: Gereksiz paketler, log dosyaları ve önbellek temizleme
- **Güncellemeler**: Otomatik güvenlik güncellemeleri
- **Yedekleme**: Kritik sistem dosyalarının otomatik yedeklenmesi
- **Performans Optimizasyonu**: Önbellek temizleme ve sistem ayarları optimizasyonu

### 📊 Raporlama
- Detaylı sağlık raporları
- JSON formatında çıktı
- Log dosyası oluşturma

## Kurulum

### 1. Bağımlılıkları Yükleyin
```bash
pip install -r requirements.txt
```

### 2. Yapılandırma Dosyası Oluşturun
```bash
python3 cloud_engineer_agent.py --init
```

### 3. Sunucu Bilgilerinizi Girin
`servers.json` dosyasını düzenleyin:

```json
{
  "servers": [
    {
      "hostname": "sunucu-ip-adresi",
      "username": "root",
      "port": 22,
      "ssh_key_path": "~/.ssh/id_rsa",
      "tags": ["production", "web"]
    }
  ]
}
```

## Kullanım

### Normal Çalıştırma
```bash
python3 cloud_engineer_agent.py
```

Agent her 5 dakikada bir sunucuları kontrol eder ve:
- Sağlık metriklerini toplar
- Güvenlik kontrolleri yapar
- Gerekli bakımları gerçekleştirir
- Rapor oluşturur

### Özellikler Detayı

#### Otomatik İyileştirme
- **CPU > 90%**: Performans optimizasyonu çalıştırır
- **Disk > 80%**: Sistem temizliği yapar
- **Saat 03:00**: Günlük güncelleme ve yedekleme yapar

#### Çıktı Dosyaları
- `cloud_engineer.log`: Detaylı log dosyası
- `report_YYYYMMDD_HHMMSS.json`: Sağlık ve bakım raporları

## Yapılandırma Seçenekleri

### SSH Kimlik Doğrulama

**SSH Anahtarı ile:**
```json
{
  "hostname": "192.168.1.100",
  "username": "root",
  "ssh_key_path": "/home/user/.ssh/id_rsa"
}
```

**Şifre ile:**
```json
{
  "hostname": "192.168.1.100",
  "username": "root",
  "password": "your_password"
}
```

### Çoklu Sunucu Desteği
```json
{
  "servers": [
    {
      "hostname": "web-server-ip",
      "username": "root",
      "ssh_key_path": "~/.ssh/id_rsa",
      "tags": ["production", "web"]
    },
    {
      "hostname": "db-server-ip",
      "username": "admin",
      "port": 2222,
      "ssh_key_path": "~/.ssh/id_rsa",
      "tags": ["production", "database"]
    }
  ]
}
```

## Güvenlik Notları

⚠️ **Önemli:**
- SSH anahtarlarını şifreli tutun
- Production ortamında şifre yerine SSH anahtarı kullanın
- Firewall kurallarınızı kontrol edin
- Düzenli olarak logları inceleyin

## Sistem Gereksinimleri

- Python 3.7+
- paramiko kütüphanesi
- Hedef sunucularda SSH erişimi
- Linux tabanlı sunucular (Debian/Ubuntu test edildi)

## Log Örneği

```
2024-01-15 10:30:00 - CloudEngineerAgent - INFO - Cloud Engineer Agent başlatılıyor...
2024-01-15 10:30:01 - CloudEngineerAgent - INFO - 2 sunucu yüklendi
2024-01-15 10:30:02 - SSHManager - INFO - 192.168.1.100 bağlantısı başarılı
2024-01-15 10:30:05 - CloudEngineerAgent - INFO - Rapor oluşturuldu: report_20240115_103005.json
```

## Gelecek Geliştirmeler

- [ ] Web dashboard
- [ ] Email/SMS bildirimleri
- [ ] Docker container desteği
- [ ] CentOS/RHEL desteği
- [ ] Otomatik firewall yönetimi
- [ ] Monitoring grafikleri
- [ ] Alert sistemi

## Lisans

MIT License

## Katkıda Bulunma

Pull request'ler ve issue'lar welcome!
