# 🚀 Cloud Engineer Agent - Tam Kapsamlı Sunucu Yönetim Sistemi

VDS/VPS sunucularınızı otomatik olarak yöneten, izleyen ve bakımını yapan enterprise-level bir cloud engineer agent.

## ✨ Özellikler

### 🔍 Sağlık İzleme (Health Monitoring)
- **CPU**: Kullanım oranı, I/O wait analizi
- **RAM**: Toplam, kullanılan, yüzde hesaplama
- **Disk**: GB bazında detaylı kullanım, trend analizi
- **Network**: In/Out bytes, rate hesaplama (bytes/sec)
- **Sistem**: Uptime, load average, context switches
- **Process**: Çalışan/toplam process sayısı
- **Sıcaklık**: CPU sıcaklık izleme (donanım destekliyorsa)

### 🔒 Güvenlik Taraması
- Başarısız SSH giriş denemeleri analizi
- Root SSH login kontrolü
- Password authentication kontrolü
- Firewall (UFW) durum kontrolü
- Açık port analizi (database portları özel kontrol)
- Sudo yetkili kullanıcı sayımı
- Bekleyen güvenlik güncellemeleri tespiti

### 🔐 SSL Sertifika Yönetimi
- Otomatik sertifika kontrolü
- Bitiş tarihi izleme (15 gün kala uyarı)
- Sertifika detayları (issuer, algorithm)

### 🐳 Docker Container Yönetimi
- Running/exited container listesi
- Container detayları (image, ports, status)

### 📊 Process Analizi
- En çok CPU/RAM tüketen top 10 process
- Process detayları (PID, user, threads)

### 🛠️ Otomatik Bakım İşlemleri
- **Cleanup**: Gereksiz paketler, loglar, önbellek temizliği
- **Update**: Paket listesi güncelleme, güvenlik yükseltmeleri
- **Backup**: /etc, /home dizinlerinin otomatik yedeklenmesi
- **Optimize**: Cache temizleme, swappiness ayarı, TCP optimizasyonu
- **Service Restart**: Servis yeniden başlatma

### 📬 Bildirim Sistemi
- **Telegram**: Bot ile anlık alert
- **Email**: SMTP üzerinden email bildirimleri
- **Alert Seviyeleri**: INFO, WARNING, ERROR, CRITICAL

### 📈 Raporlama
- JSON formatında detaylı raporlar
- Her iterasyon için timestamp'li dosyalar
- latest_report.json ile en son duruma erişim

## 🚀 Kurulum

```bash
# Bağımlılıkları yükle
pip install paramiko scp pyyaml requests

# Örnek config oluştur
python3 cloud_engineer_agent.py --init

# Config dosyasını düzenle (servers.json)
nano servers.json

# Agent'ı başlat
python3 cloud_engineer_agent.py
```

## 📝 Yapılandırma (servers.json)

```json
{
  "servers": [
    {
      "hostname": "192.168.1.100",
      "username": "root",
      "port": 22,
      "ssh_key_path": "~/.ssh/id_rsa",
      "tags": ["production", "web"],
      "environment": "production",
      "backup_enabled": true,
      "auto_maintenance": true,
      "notification_enabled": true
    }
  ],
  "global_config": {
    "notifications": {
      "telegram": {
        "enabled": true,
        "bot_token": "YOUR_BOT_TOKEN",
        "chat_id": "YOUR_CHAT_ID"
      },
      "email": {
        "enabled": false,
        "smtp_server": "smtp.gmail.com",
        "smtp_port": 587,
        "username": "your@email.com",
        "password": "your_password",
        "recipients": ["admin@company.com"]
      }
    },
    "ssl_domains": ["example.com", "api.example.com"],
    "thresholds": {
      "cpu_warning": 80,
      "cpu_critical": 95,
      "memory_warning": 80,
      "memory_critical": 95,
      "disk_warning": 80,
      "disk_critical": 95
    }
  }
}
```

## 🎯 Kullanım Senaryoları

### Otomatik Disk Temizliği
Disk kullanımı %80'i geçerse otomatik cleanup çalıştırır.

### Performans Optimizasyonu
CPU kullanımı %90'ı geçerse cache temizleme ve TCP optimizasyonu yapar.

### Günlük Bakım (Saat 03:00)
- Sistem güncellemelerini yapar
- Kritik verileri yedekler
- Son 7 yedeği tutar, eskileri siler

### Güvenlik Alert'leri
- Root login aktifse HIGH severity alert
- Database portu dışarı açıksa CRITICAL alert
- 50+ başarısız giriş denemesi HIGH alert

### SSL Sertifika Uyarısı
Sertifika bitimine 15 gün kala WARNING alert gönderir.

## 📊 Çıktı Örneği

```json
{
  "timestamp": "2024-01-15T10:30:00",
  "iteration": 5,
  "servers": [{
    "hostname": "192.168.1.100",
    "health": {
      "cpu_usage": 45.2,
      "memory_usage": 62.5,
      "memory_total_gb": 16.0,
      "disk_usage": 55.0,
      "disk_total_gb": 500.0,
      "network_in_rate": 1024.5,
      "network_out_rate": 512.3,
      "uptime_seconds": 864000,
      "load_average": [1.2, 1.5, 1.3]
    },
    "security_issues": [],
    "maintenance": [],
    "alerts": []
  }],
  "total_alerts": 0
}
```

## 🔧 Gelişmiş Özellikler

### Risk Seviyeleri
- **LOW**: Cleanup, backup
- **MEDIUM**: System update, service restart
- **HIGH**: Security patches
- **CRITICAL**: Kernel updates (manuel onay gerektirir)

### Auto-Maintenance Kuralları
| Durum | Aksiyon |
|-------|---------|
| Disk > 80% | Cleanup çalıştır |
| CPU > 90% | Performance optimize |
| Saat 03:00 | Update + Backup |
| Security issue | Alert gönder |

## 🛡️ Güvenlik Notları

- SSH key-based authentication önerilir
- Password config dosyasında şifrelenmeli
- Notification token'ları environment variable'dan okunabilir
- Audit log tüm işlemleri kaydeder

## 📈 Gelecek Geliştirmeler

- [ ] Machine learning ile anomali tespiti
- [ ] Multi-cloud desteği (AWS, Azure, GCP)
- [ ] Kubernetes cluster yönetimi
- [ ] Log aggregation ve merkezi analiz
- [ ] Web dashboard
- [ ] REST API
- [ ] Plugin sistemi

## 🤝 Katkıda Bulunma

Pull request'ler ve issue'lar welcome!

## 📄 Lisans

MIT License
