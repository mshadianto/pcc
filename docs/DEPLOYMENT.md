# 🚀 PCC Deployment Guide — VPS SumoPod

**Target**: VPS `43.157.213.14` (warmindo/aaPanel)
**Domain**: `pcc.mshadianto.my.id` (Cloudflare zone Bapak — Zone ID `26e6765b5de6931ebfa4df4f92baf18a`)
**Estimasi waktu**: 45 menit

---

## 📋 Prasyarat

- [ ] SSH access ke VPS `43.157.213.14`
- [ ] Docker & Docker Compose terinstall di VPS (aaPanel biasanya sudah)
- [ ] DNS record di Cloudflare (`mshadianto.my.id` zone):
      - Tipe: `A`
      - Name: `pcc`
      - Target: `43.157.213.14`
      - Proxy: **DNS only (grey cloud)** dulu supaya Let's Encrypt bisa issue SSL, nanti bisa di-enable proxy (orange cloud) setelah SSL aktif
- [ ] Groq API key (dapat gratis di [console.groq.com](https://console.groq.com))
- [ ] GitHub Personal Access Token dengan scope `repo`
- [ ] WhatsApp aktif di nomor yang akan jadi bot (bisa nomor kedua)

### Setup DNS via Cloudflare Dashboard

1. Login ke [dash.cloudflare.com](https://dash.cloudflare.com)
2. Pilih zone `mshadianto.my.id` (Zone ID: `26e6765b5de6931ebfa4df4f92baf18a`)
3. **DNS → Records → Add record**:
   - Type: `A`
   - Name: `pcc`
   - IPv4: `43.157.213.14`
   - Proxy status: **DNS only** (klik orange cloud jadi grey)
   - TTL: Auto
4. Save
5. Verifikasi dari laptop: `dig pcc.mshadianto.my.id +short` → harus return `43.157.213.14`

### Setup DNS via Cloudflare API (alternatif cepat)

Kalau Bapak prefer command line (pakai `CLOUDFLARE_API_TOKEN` yang sudah ada di memory):

```bash
curl -X POST \
  "https://api.cloudflare.com/client/v4/zones/26e6765b5de6931ebfa4df4f92baf18a/dns_records" \
  -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  -H "Content-Type: application/json" \
  --data '{
    "type": "A",
    "name": "pcc",
    "content": "43.157.213.14",
    "ttl": 1,
    "proxied": false
  }'
```

---

## 1️⃣ Upload Project ke VPS

Dari laptop Bapak:

```bash
# Dari folder lokal tempat ekstrak PCC
cd /path/to/pcc

# Upload ke VPS
rsync -avz --exclude node_modules --exclude __pycache__ \
    ./ root@43.157.213.14:/opt/pcc/

# Atau via scp
scp -r . root@43.157.213.14:/opt/pcc/
```

Lalu SSH masuk:

```bash
ssh root@43.157.213.14
cd /opt/pcc
```

## 2️⃣ Generate SSH Key untuk Monitor VPS Lain

PCC butuh SSH key untuk monitor VPS `43.128.106.71`, `43.157.225.254`, `43.157.247.84`:

```bash
# Di VPS 43.157.213.14 (tempat PCC dijalankan)
mkdir -p /opt/pcc/backend/secrets
ssh-keygen -t ed25519 -f /opt/pcc/backend/secrets/id_ed25519 -N "" -C "pcc-monitor"

# Copy public key
cat /opt/pcc/backend/secrets/id_ed25519.pub
```

Lalu **di setiap VPS lain** (`43.128.106.71`, dst), tambahkan public key tersebut ke `~/.ssh/authorized_keys`:

```bash
# Dari laptop, tambahkan public key ke VPS target
ssh-copy-id -i /opt/pcc/backend/secrets/id_ed25519.pub root@43.128.106.71
ssh-copy-id -i /opt/pcc/backend/secrets/id_ed25519.pub root@43.157.225.254
ssh-copy-id -i /opt/pcc/backend/secrets/id_ed25519.pub root@43.157.247.84

# Test koneksi
ssh -i /opt/pcc/backend/secrets/id_ed25519 root@43.128.106.71 'echo ok'
```

Set permission proper:

```bash
chmod 700 /opt/pcc/backend/secrets
chmod 600 /opt/pcc/backend/secrets/id_ed25519
```

## 3️⃣ Konfigurasi Environment

```bash
cd /opt/pcc

# Root env (untuk docker-compose)
cp .env.example .env
nano .env
# Isi POSTGRES_PASSWORD dan WAHA_API_KEY dengan string random

# Backend env
cp backend/.env.example backend/.env
nano backend/.env
```

Isi `backend/.env` minimal dengan:

```env
APP_ENV=production
APP_SECRET_KEY=<openssl rand -hex 32>

# DB - akan di-override docker-compose
DATABASE_URL=postgresql+asyncpg://pcc:PASSWORD@postgres:5432/pcc

# WhatsApp
WA_ALLOWED_SENDERS=6281596588833
WA_OWNER_NUMBER=6281596588833
WAHA_API_KEY=<sama dengan di root .env>
WAHA_WEBHOOK_SECRET=<openssl rand -hex 32>

# GitHub
GITHUB_TOKEN=ghp_xxxxxxxxxxxxx
GITHUB_USERNAME=mshadianto
GITHUB_WEBHOOK_SECRET=<openssl rand -hex 32>

# Groq (gratis di console.groq.com)
GROQ_API_KEY=gsk_xxxxxxxxxxxxx
GROQ_MODEL=llama-3.3-70b-versatile

# Supabase (optional - untuk discover projects)
SUPABASE_ORG_ID=mdkedesqanhufpursvfp
SUPABASE_ACCESS_TOKEN=sbp_xxxxxxxxxxxxx

# Cloudflare (sesuai memory)
CLOUDFLARE_API_TOKEN=<token>
CLOUDFLARE_ACCOUNT_ID=8bfc6525249dff0fc36ea86cf21f7f1f
CLOUDFLARE_ZONE_ID=26e6765b5de6931ebfa4df4f92baf18a

# SSH
SSH_PRIVATE_KEY_PATH=/app/secrets/id_ed25519

# Vault (untuk encrypt secrets di DB)
VAULT_ENCRYPTION_KEY=<openssl rand -base64 32>
```

**Quick command untuk generate semua secret:**

```bash
echo "APP_SECRET_KEY=$(openssl rand -hex 32)"
echo "WAHA_API_KEY=$(openssl rand -hex 16)"
echo "WAHA_WEBHOOK_SECRET=$(openssl rand -hex 32)"
echo "GITHUB_WEBHOOK_SECRET=$(openssl rand -hex 32)"
echo "VAULT_ENCRYPTION_KEY=$(openssl rand -base64 32)"
```

## 4️⃣ Start Stack

```bash
cd /opt/pcc
docker compose up -d --build

# Cek semua healthy
docker compose ps
docker compose logs backend --tail=50
docker compose logs waha --tail=20
```

Seharusnya terlihat 5 containers: `pcc-postgres`, `pcc-redis`, `pcc-waha`, `pcc-backend`, `pcc-frontend`.

## 5️⃣ Konfigurasi aaPanel Nginx (Reverse Proxy)

Di aaPanel (biasanya di port `8888` atau `7800`):

1. **Websites → Add Site**
2. Domain: `pcc.mshadianto.my.id`
3. Setelah dibuat, klik **Setting** pada site tersebut
4. Menu **Reverse Proxy → Add Reverse Proxy**:
   - Proxy name: `pcc-frontend`
   - Target URL: `http://127.0.0.1:8801`
   - Send Domain: `$host`
5. Apply

Tambah lokasi untuk API & webhooks (edit config manual):

```nginx
# Di dalam server block aaPanel (biasanya di /www/server/panel/vhost/nginx/pcc.mshadianto.my.id.conf)

location /api/ {
    proxy_pass http://127.0.0.1:8800/api/;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_read_timeout 120s;
}

location /webhooks/ {
    proxy_pass http://127.0.0.1:8800/webhooks/;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    client_max_body_size 10M;
}
```

## 6️⃣ SSL (Let's Encrypt via aaPanel)

1. Di aaPanel, masuk ke site `pcc.mshadianto.my.id`
2. Tab **SSL → Let's Encrypt**
3. Apply

atau bisa via Cloudflare Flexible SSL (proxy on).

## 7️⃣ Setup WAHA (WhatsApp Gateway)

### Akses WAHA Dashboard

WAHA running di `127.0.0.1:3000` (tidak expose public). Akses via SSH tunnel dari laptop:

```bash
# Dari laptop Bapak
ssh -L 3000:127.0.0.1:3000 root@43.157.213.14

# Sekarang buka browser di laptop:
# http://localhost:3000/dashboard
```

### Start Session & Scan QR

1. Klik **Start** pada session `default`
2. Akan muncul QR code
3. Di HP buka WhatsApp → **Settings → Linked Devices → Link a device**
4. Scan QR tersebut
5. Tunggu status berubah jadi **WORKING**

### Set Webhook

Webhook sudah di-set otomatis via env `WHATSAPP_HOOK_URL=http://backend:8800/webhooks/whatsapp` di docker-compose. Verifikasi dengan kirim pesan `/help` dari nomor `08159658833` ke nomor yang sudah login di WAHA.

## 8️⃣ Init Database

Schema auto-load saat postgres first run (via volume mount di `docker-compose.yml`). Verifikasi:

```bash
docker compose exec postgres psql -U pcc -d pcc -c "\dt"

# Seharusnya list 11 tabel
# projects, vps_servers, deployments, dll
```

Cek seed data:

```bash
docker compose exec postgres psql -U pcc -d pcc -c "SELECT slug, name, lifecycle FROM projects ORDER BY name;"
```

Bapak akan lihat 11 proyek (BAYAN AI, NASAB, PadelPro, dsb).

## 9️⃣ Test End-to-End

```bash
# Dari laptop
curl https://pcc.mshadianto.my.id/api/health
# {"status":"ok"}

curl https://pcc.mshadianto.my.id/api/projects | jq length
# 11
```

Lalu kirim WA `/status` dari nomor `08159658833` ke nomor bot. Seharusnya dapat balasan dalam 3-5 detik.

## 🔟 Setup GitHub Webhook (Optional)

Untuk auto-tracking push events:

1. Di setiap repo penting (mis. `mshadianto/bayan_ai`):
   - **Settings → Webhooks → Add webhook**
   - Payload URL: `https://pcc.mshadianto.my.id/webhooks/github`
   - Content type: `application/json`
   - Secret: nilai `GITHUB_WEBHOOK_SECRET` dari `.env`
   - Events: `Just the push event` (atau `Send me everything`)
2. Ketika Bapak push, notifikasi otomatis masuk ke WA

Atau pakai org-level webhook di `github.com/mshadianto` (apply ke semua repo sekaligus).

## 🔄 Maintenance

```bash
# Update PCC (setelah upload versi baru)
cd /opt/pcc
docker compose pull
docker compose up -d --build

# Logs
docker compose logs -f backend
docker compose logs -f waha

# Backup DB
docker compose exec postgres pg_dump -U pcc pcc > /backup/pcc-$(date +%Y%m%d).sql

# Restart 1 service
docker compose restart backend
```

## 🐛 Troubleshooting

| Gejala | Cause | Solusi |
|--------|-------|--------|
| WA tidak merespons | WAHA session disconnect | `docker compose logs waha` → rescan QR via dashboard |
| Frontend 502 Bad Gateway | Backend belum ready | Tunggu 30s, cek `docker compose logs backend` |
| SSH ke VPS lain gagal | Public key belum ditambah | `cat backend/secrets/id_ed25519.pub` lalu copy ke VPS target |
| `/ai` jawab error Groq | API key salah/invalid | Cek `GROQ_API_KEY` di `backend/.env`, restart backend |
| Database connection refused | Postgres belum healthy | `docker compose ps` cek status, `docker compose logs postgres` |
| Webhook WA tidak masuk | WAHA tidak bisa hit backend | Cek WAHA env `WHATSAPP_HOOK_URL`, harus `http://backend:8800/...` (pakai service name, bukan localhost) |

## 🎯 Next Steps Setelah Live

1. **Populate domain & service_name** untuk proyek-proyek existing via UI atau SQL:
   ```sql
   UPDATE projects
   SET service_name = 'bayan-ai', health_check_url = 'https://bayan.bpkhlimited.com',
       vps_id = (SELECT id FROM vps_servers WHERE name = 'sumopod-bayan')
   WHERE slug = 'bayan-ai';
   ```
2. **Discover & connect project-project lain** yang ada di VPS `43.157.225.254` dan `43.157.247.84` (yang masih "untuk didiscover")
3. **Integrate heartbeat** di aplikasi-aplikasi Bapak: tambah cron yang POST ke `/webhooks/heartbeat/{slug}` tiap menit
4. **Setup Cloudflare API token** untuk sync DNS records dengan project registry
5. **Invite Bank Muamalat / BPKH Limited** kalau mau jadikan ini standard platform

---

**Selamat!** 🎉 PCC Bapak sekarang live. Send `/help` via WA untuk mulai kontrol portfolio dari mana saja.

_"Curious → Coding → Deploy → Repeat, now with full visibility."_
