"""Aplikasi lokal untuk menyimpan pesan terenkripsi dan membukanya sesuai tanggal WIB."""

import os
import secrets
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import click
import pymysql
from dotenv import load_dotenv
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from crypto import decrypt, encrypt

ROOT = Path(__file__).resolve().parent
WIB = ZoneInfo("Asia/Jakarta")
CATEGORIES = ("Harapan", "Prediksi", "Pengingat")


def create_app(test_config=None):
    """Siapkan konfigurasi, koneksi database, dan rute aplikasi Flask."""
    load_dotenv(ROOT / ".env")
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("APP_SECRET"),
        ENCRYPTION_KEY=os.getenv("ENCRYPTION_KEY", ""),
        DB_HOST=os.getenv("DB_HOST", "127.0.0.1"),
        DB_PORT=int(os.getenv("DB_PORT", "3308")),
        DB_USER=os.getenv("DB_USER", "kapsul"),
        DB_PASSWORD=os.getenv("DB_PASSWORD", ""),
        DB_NAME=os.getenv("DB_NAME", "kapsul_pesan"),
        MAX_CONTENT_LENGTH=128 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)
    try:
        app.config["CRYPTO_KEY"] = bytes.fromhex(app.config["ENCRYPTION_KEY"])
        if (
            len(app.config["CRYPTO_KEY"]) != 32
            or not app.secret_key
            or len(app.secret_key) < 32
        ):
            raise ValueError()
    except ValueError as exc:
        raise RuntimeError(
            "Isi APP_SECRET dan ENCRYPTION_KEY yang valid di .env; baca README."
        ) from exc

    def now():
        return datetime.now(WIB)

    def db():
        # Koneksi dipakai ulang selama permintaan yang sama, lalu ditutup oleh close_db.
        if "db" not in g:
            g.db = pymysql.connect(
                host=app.config["DB_HOST"],
                port=app.config["DB_PORT"],
                user=app.config["DB_USER"],
                password=app.config["DB_PASSWORD"],
                database=app.config["DB_NAME"],
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=True,
                init_command="SET time_zone = '+07:00'",
            )
        return g.db

    def query(sql, args=(), one=False):
        """Jalankan SQL dengan parameter terpisah dari teks kueri."""
        with db().cursor() as cursor:
            cursor.execute(sql, args)
            if sql.lstrip().upper().startswith("SELECT"):
                return cursor.fetchone() if one else cursor.fetchall()
            return cursor.lastrowid

    def capsule(cid):
        row = query("SELECT * FROM capsules WHERE id=%s", (cid,), one=True)
        if row is None:
            abort(404)
        return row

    @app.teardown_appcontext
    def close_db(error):
        conn = g.pop("db", None)
        if conn:
            conn.close()

    @app.before_request
    def csrf_check():
        # Token CSRF memeriksa kecocokan formulir dengan sesi browser pengguna.
        session.setdefault("csrf", secrets.token_hex(32))
        if request.method == "POST" and not secrets.compare_digest(
            request.form.get("csrf", ""), session["csrf"]
        ):
            abort(400, description="Formulir kedaluwarsa. Muat ulang halaman, lalu coba lagi.")

    @app.after_request
    def headers(response):
        # Halaman dapat memuat pesan pribadi, sehingga browser diminta tidak menyimpannya.
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "img-src 'self' data:; frame-ancestors 'none'; form-action 'self'; base-uri 'self'"
        )
        return response

    @app.context_processor
    def context():
        return dict(today=now().date(), categories=CATEGORIES)

    @app.template_filter("tanggal")
    def tanggal(value):
        months = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
        return f"{value.day:02d} {months[value.month - 1]} {value.year}"

    @app.get("/")
    def index():
        rows = query("SELECT * FROM capsules ORDER BY unlock_date, id DESC")
        counts = dict(
            total=len(rows),
            ready=sum(
                r["unlock_date"] <= now().date() and not r["opened_at"] for r in rows
            ),
        )
        selected = request.args.get("status", "semua")
        if selected == "tersegel":
            rows = [
                r for r in rows
                if r["unlock_date"] > now().date() and not r["opened_at"]
            ]
        elif selected == "siap":
            rows = [
                r for r in rows
                if r["unlock_date"] <= now().date() and not r["opened_at"]
            ]
        elif selected == "dibuka":
            rows = [r for r in rows if r["opened_at"]]
        return render_template("index.html", capsules=rows, counts=counts, selected=selected)

    def form_values(existing=None):
        """Ambil isian formulir dan periksa batas input sebelum data disimpan."""
        values = dict(request.form) if request.method == "POST" else dict(existing or {})
        if existing:
            # ID tetap diperlukan untuk tautan kembali saat formulir edit tidak valid.
            values["id"] = existing["id"]
        errors = []
        if request.method == "POST":
            values["title"] = values.get("title", "").strip()
            message = values.get("message", "")
            if not 1 <= len(values["title"]) <= 120:
                errors.append("Judul harus berisi 1–120 karakter.")
            if values.get("category") not in CATEGORIES:
                errors.append("Pilih kategori yang tersedia.")
            try:
                values["unlock_date"] = date.fromisoformat(values.get("unlock_date", ""))
            except ValueError:
                errors.append("Isi tanggal pembukaan yang valid.")
            if (not existing and not message.strip()) or (message and not message.strip()):
                errors.append("Pesan tidak boleh kosong atau hanya berisi spasi.")
            if len(message) > 4000 or len(message.encode("utf-8")) > 16000:
                errors.append("Pesan terlalu panjang. Batasnya 4.000 karakter atau 16.000 byte UTF-8.")
        return values, errors

    @app.route("/kapsul/baru", methods=["GET", "POST"])
    def new():
        values, errors = form_values()
        if request.method == "POST" and not errors:
            encrypted = encrypt(values["message"], app.config["CRYPTO_KEY"])
            cid = query(
                "INSERT INTO capsules (title,category,unlock_date,ciphertext,nonce,auth_tag) "
                "VALUES (%s,%s,%s,%s,%s,%s)",
                (
                    values["title"], values["category"], values["unlock_date"],
                    encrypted["ciphertext"], encrypted["nonce"], encrypted["auth_tag"],
                ),
            )
            flash("Pesan berhasil disimpan. Kapsul dapat dibuka mulai tanggal yang dipilih.")
            return redirect(url_for("detail", cid=cid))
        return (
            render_template("form.html", values=values, errors=errors, editing=False),
            422 if errors else 200,
        )

    @app.get("/kapsul/<int:cid>")
    def detail(cid):
        row = capsule(cid)
        message = None
        # Pesan asli hanya ditampilkan setelah kapsul dibuka dan tanggalnya terpenuhi.
        if row["opened_at"] and row["unlock_date"] <= now().date():
            try:
                message = decrypt(row, app.config["CRYPTO_KEY"])
            except ValueError as exc:
                abort(409, description=str(exc))
        return render_template("detail.html", capsule=row, message=message)

    @app.post("/kapsul/<int:cid>/buka")
    def open_capsule(cid):
        row = capsule(cid)
        # Batas tanggal diperiksa di server. Ini aturan aplikasi, bukan time-lock kriptografi.
        if row["unlock_date"] > now().date():
            abort(403, description="Kapsul ini belum waktunya dibuka.")
        try:
            decrypt(row, app.config["CRYPTO_KEY"])
        except ValueError as exc:
            abort(409, description=str(exc))
        query(
            "UPDATE capsules SET opened_at=COALESCE(opened_at,%s) WHERE id=%s",
            (now().replace(tzinfo=None), cid),
        )
        return redirect(url_for("detail", cid=cid))

    @app.route("/kapsul/<int:cid>/edit", methods=["GET", "POST"])
    def edit(cid):
        row = capsule(cid)
        if row["opened_at"]:
            abort(409, description="Kapsul yang sudah dibuka tidak dapat diubah.")
        values, errors = form_values(row)
        if request.method == "POST" and not errors:
            # Tanpa pesan pengganti, gunakan data terenkripsi lama tanpa mendekripsinya.
            encrypted = (
                encrypt(values["message"], app.config["CRYPTO_KEY"])
                if values.get("message") else row
            )
            query(
                "UPDATE capsules SET title=%s,category=%s,unlock_date=%s,"
                "ciphertext=%s,nonce=%s,auth_tag=%s WHERE id=%s AND opened_at IS NULL",
                (
                    values["title"], values["category"], values["unlock_date"],
                    encrypted["ciphertext"], encrypted["nonce"], encrypted["auth_tag"], cid,
                ),
            )
            flash("Kapsul berhasil diperbarui.")
            return redirect(url_for("detail", cid=cid))
        return (
            render_template("form.html", values=values, errors=errors, editing=True),
            422 if errors else 200,
        )

    @app.route("/kapsul/<int:cid>/hapus", methods=["GET", "POST"])
    def delete(cid):
        row = capsule(cid)
        if request.method == "POST":
            query("DELETE FROM capsules WHERE id=%s", (cid,))
            flash("Kapsul telah dihapus.")
            return redirect(url_for("index"))
        return render_template("delete.html", capsule=row)

    @app.errorhandler(pymysql.MySQLError)
    def database_error(error):
        # Catat kode kesalahan saja agar detail koneksi tidak masuk ke log.
        app.logger.error("MySQL error code: %s", error.args[0] if error.args else "unknown")
        return render_template(
            "error.html",
            message="Database belum dapat diakses. Periksa layanan MySQL dan konfigurasi .env.",
            code=503,
        ), 503

    for status in (400, 403, 404, 409, 413):
        def error_page(error):
            return render_template("error.html", message=error.description, code=error.code), error.code
        app.register_error_handler(status, error_page)

    @app.cli.command("init-db")
    def init_db():
        query((ROOT / "database/schema.sql").read_text())
        click.echo("Tabel capsules siap; data lama dipertahankan.")

    @app.cli.command("seed-demo")
    def seed_demo():
        if query("SELECT COUNT(*) AS n FROM capsules", one=True)["n"]:
            raise click.ClickException(
                "Data contoh hanya dapat dibuat pada tabel kosong agar tidak ada data ganda."
            )
        examples = [
            (
                "Untuk aku yang sudah berani", "Harapan", 30,
                "Semoga kamu sudah memulai hal yang selama ini ditunda. "
                "Satu langkah kecil tetap berarti. — Dirimu hari ini",
            ),
            (
                "Sebuah pengingat kecil", "Pengingat", 0,
                "Kamu tidak harus menyelesaikan semuanya hari ini. "
                "Tarik napas, lalu lanjutkan satu per satu. 🌱",
            ),
            (
                "Tebakan untuk tahun depan", "Prediksi", 365,
                "Aku akan selesai membuat proyek pertamaku dan bisa menjelaskan "
                "cara kerjanya dengan percaya diri.",
            ),
        ]
        for title, category, days, message in examples:
            encrypted = encrypt(message, app.config["CRYPTO_KEY"])
            query(
                "INSERT INTO capsules (title,category,unlock_date,ciphertext,nonce,auth_tag) "
                "VALUES (%s,%s,%s,%s,%s,%s)",
                (
                    title, category, now().date() + timedelta(days=days),
                    encrypted["ciphertext"], encrypted["nonce"], encrypted["auth_tag"],
                ),
            )
        click.echo("Tiga kapsul fiktif dibuat, satu siap dibuka hari ini (WIB).")

    return app
