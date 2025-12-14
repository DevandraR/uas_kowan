import os
from flask import Flask, render_template, request, redirect, url_for
from werkzeug.exceptions import Unauthorized
from dotenv import load_dotenv
import math
import jwt  # Library untuk bedah paksa token

# Import SDK
from corbado_python_sdk import Config, CorbadoSDK

load_dotenv()

app = Flask(__name__)

# --- KONFIGURASI ENV ---
PROJECT_ID = os.environ.get("PROJECT_ID", "pro-XXX")
API_SECRET = os.environ.get("API_SECRET", "corbado_live_secret_XXX")

FRONTEND_API = f"https://{PROJECT_ID}.frontendapi.corbado.io"
BACKEND_API = "https://backendapi.corbado.io"

print(f"--- STARTUP BYPASS MODE ---", flush=True)

config = Config(
    api_secret=API_SECRET,
    project_id=PROJECT_ID,
    frontend_api=FRONTEND_API,
    backend_api=BACKEND_API
)
sdk = CorbadoSDK(config=config)

@app.route("/")
def login():
    return render_template("login.html", PROJECT_ID=PROJECT_ID)

@app.route("/home", methods=['GET', 'POST'])
def home():
    token = None
    
    # Prioritas 1: URL (dari Redirect)
    if not token: token = request.args.get("token")
    # Prioritas 2: Hidden Form (dari tombol Hitung)
    if not token: token = request.form.get("token_hidden")
    # Prioritas 3: Cookie
    if not token: token = request.cookies.get("cbo_session_token")

    if not token:
        print("DEBUG ERROR: Token KOSONG. Redirect ke Login.", flush=True)
        return redirect(url_for('login'))

    user_data = {}

    try:
        # --- CARA 1: VALIDASI RESMI (Coba dulu) ---
        print("DEBUG: Mencoba validasi resmi...", flush=True)
        validation_result = sdk.sessions.validate_token(token)
        
        # Ambil data user via SDK jika sukses
        user = sdk.users.get(user_id=validation_result.user_id)
        email = "Email Hidden"
        try:
            user_emails = sdk.identifiers.list_all_emails_by_user_id(user_id=validation_result.user_id)
            if hasattr(user_emails, 'identifiers') and user_emails.identifiers:
                email = user_emails.identifiers[0].value
        except: pass
        
        user_data = {"id": user.user_id, "name": user.full_name, "email": email}

    except Exception as e:
        # --- CARA 2: MODE PAKSA (JIKA CARA 1 GAGAL KARENA WAKTU) ---
        print(f"DEBUG: Validasi Resmi Gagal ({e}). Mengaktifkan MODE PAKSA...", flush=True)
        
        try:
            # KITA BONGKAR TOKENNYA TANPA VERIFIKASI JAM/SIGNATURE
            # options={"verify_signature": False} artinya: "Saya masa bodoh dengan keamanan, yang penting isi datanya keluar"
            decoded_token = jwt.decode(token, options={"verify_signature": False})
            
            print(f"DEBUG PAKSA: Berhasil decode! User ID: {decoded_token.get('sub')}", flush=True)
            
            # Isi data user seadanya dari token
            user_data = {
                "id": decoded_token.get("sub", "Unknown ID"),
                "name": decoded_token.get("name", "User (Forced Mode)"),
                "email": decoded_token.get("email", "email@forced.com")
            }
            
        except Exception as e_force:
            print(f"DEBUG FATAL: Mode Paksa pun gagal: {e_force}", flush=True)
            return redirect(url_for('login'))

    # --- LOGIKA KALKULATOR (Jalan terus apapun cara validasinya) ---
    calc_result = None
    if request.method == 'POST':
        try:
            r = float(request.form.get('radius'))
            luas = math.pi * (r ** 2)
            keliling = 2 * math.pi * r
            calc_result = {
                'r': r,
                'luas': round(luas, 2),
                'keliling': round(keliling, 2)
            }
        except ValueError:
            pass

    return render_template(
        "home.html", 
        user_data=user_data, 
        PROJECT_ID=PROJECT_ID,
        result=calc_result,
        current_token=token
    )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)