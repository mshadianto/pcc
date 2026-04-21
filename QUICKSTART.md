# 🚀 PCC — QUICK START untuk Pak Sopian

**TLDR: 3 langkah utama, ~45 menit total.**

---

## ⚡ Langkah 1: Upload ke VPS (5 menit)

Dari laptop Bapak:

```bash
unzip pcc.zip
cd pcc
rsync -avz --exclude node_modules --exclude __pycache__ \
  ./ root@43.157.213.14:/opt/pcc/
```

## ⚡ Langkah 2: Setup VPS (15 menit)

SSH masuk lalu:

```bash
ssh root@43.157.213.14
cd /opt/pcc

# Generate SSH key untuk monitor VPS lain
mkdir -p backend/secrets
ssh-keygen -t ed25519 -f backend/secrets/id_ed25519 -N "" -C "pcc-monitor"
chmod 700 backend/secrets && chmod 600 backend/secrets/id_ed25519

# Tampilkan public key, lalu tambahkan ke 3 VPS lain
cat backend/secrets/id_ed25519.pub
# → copy, lalu di laptop:
#   ssh-copy-id -i <pubkey> root@43.128.106.71
#   ssh-copy-id -i <pubkey> root@43.157.225.254
#   ssh-copy-id -i <pubkey> root@43.157.247.84

# Setup env files
cp .env.example .env
cp backend/.env.example backend/.env

# Generate semua secret sekaligus
echo "APP_SECRET_KEY=$(openssl rand -hex 32)"
echo "WAHA_API_KEY=$(openssl rand -hex 16)"
echo "WAHA_WEBHOOK_SECRET=$(openssl rand -hex 32)"
echo "GITHUB_WEBHOOK_SECRET=$(openssl rand -hex 32)"
echo "VAULT_ENCRYPTION_KEY=$(openssl rand -base64 32)"
# Copy-paste output ke backend/.env

# Edit .env files
nano .env                # isi POSTGRES_PASSWORD + WAHA_API_KEY
nano backend/.env        # isi GROQ_API_KEY, GITHUB_TOKEN, secrets di atas

# Launch!
docker compose up -d --build
docker compose ps        # pastikan 5 containers healthy
```

## ⚡ Langkah 3: Setup WhatsApp (10 menit)

Dari laptop Bapak (SSH tunnel ke WAHA dashboard):

```bash
ssh -L 3000:127.0.0.1:3000 root@43.157.213.14
```

Di browser laptop:
1. Buka `http://localhost:3000/dashboard`
2. Klik **Start** pada session `default`
3. QR code muncul → scan dari HP (WhatsApp → Linked Devices)
4. Status berubah jadi **WORKING**

Dari nomor `08159658833`, kirim ke nomor yang login:
```
/help
```

Seharusnya dapat balasan dalam 5 detik. 🎉

---

## 🎯 Setelah Live — Yang Bisa Dilakukan

**Via WhatsApp** (kapanpun, dimanapun):
```
/status              → ringkasan 11 proyek + 4 VPS
/vps                 → cek disk/RAM/load semua VPS
/deploy bayan-ai     → trigger redeploy BAYAN AI
/logs nasab 50       → baca log NASAB
/ai project mana yang deploy-nya paling sering minggu ini?
```

**Via Dashboard Web**:
- `https://pcc.mshadianto.my.id` (setelah aaPanel setup SSL)
- Grid view 11 proyek dengan status real-time
- AI chat dengan context portfolio
- VPS monitoring live

**Auto-pilot**:
- Daily digest jam 07:00 WIB setiap hari
- Alert WA kalau VPS down > 2 menit
- GitHub push notification
- Auto-incident creation + deduplication

---

## 📚 Dokumen Lengkap

Kalau ada yang bingung, buka:

- **`docs/DEPLOYMENT.md`** — panduan super detail step-by-step
- **`docs/ARCHITECTURE.md`** — penjelasan arsitektur end-to-end
- **`README.md`** — overview fitur & command cheatsheet

---

## 🆘 Troubleshooting Cepat

| Problem | Solusi |
|---------|--------|
| `docker compose up` error | `docker compose logs` untuk cek error, biasanya env salah |
| WhatsApp tidak merespon | Rescan QR di WAHA dashboard (`localhost:3000`) |
| AI error Groq | Dapatkan key gratis di `console.groq.com`, isi di `backend/.env` |
| Frontend 502 | Tunggu 30 detik, backend masih starting |
| SSH ke VPS lain gagal | Public key belum di-copy ke `~/.ssh/authorized_keys` VPS target |

---

## 💰 Biaya Operasional

- **VPS 43.157.213.14**: existing (tidak nambah biaya)
- **Groq API**: FREE tier cukup untuk penggunaan pribadi
- **Supabase**: bisa pakai existing org atau self-hosted PostgreSQL di VPS
- **Cloudflare DNS**: free
- **WAHA**: open-source, self-hosted
- **Total tambahan per bulan: Rp 0** 🎉

---

**Siap deploy, Pak!** Kalau ada kendala, balas di chat lain — saya lanjutkan bantu debug.

_Barakallahu fiik._ 🤝
