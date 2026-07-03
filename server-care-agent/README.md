# Server Care Agent
Tek sunuculu VDS/VPS ortamları için kapalı devre (SaaS olmayan) defansif güvenlik, log izleme ve bakım ajanı.

## Kurulum
```bash
sudo bash install.sh
```

## Güvenlik Modeli
Bu ajan "Read-only/Suggest" ağırlıklı çalışır. `HIGH` veya `CRITICAL` işlemleri (DB restart, kural silme, kullanıcı silme) asla otomatik yapmaz. Sadece raporlar.
Daha katı güvenlik için root yerine `servercare` kullanıcısı ve `sudoers` allowlist kullanabilirsiniz. (Örnekler kod yorumlarındadır).

## Manuel Kullanım
```bash
cd /opt/server-care-agent
sudo ./venv/bin/python agent.py --dry-run
```
