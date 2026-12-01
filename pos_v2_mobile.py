import streamlit as st
import sqlite3, hashlib, re, os, io, socket, qrcode, urllib.parse, random, string
import pandas as pd
import streamlit.components.v1 as components
from datetime import datetime, date, timedelta

st.set_page_config(page_title="POS Comercial V2 Pro MZ", page_icon="🏪", layout="wide")

st.markdown("""
<style>
    .stButton > button { min-height: 46px; font-weight: bold; border-radius: 10px; transition: all 0.2s; }
    .stButton > button:hover { transform: translateY(-1px); box-shadow: 0 4px 12px rgba(245,158,11,0.35); }
    .hero-loja { background: linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #b45309 100%); padding: 18px 22px; border-radius: 16px; color: #ffffff; border: 1px solid #f59e0b; margin-bottom: 14px; }
    .badge-vermelho { background: #dc2626; color: white; padding: 3px 9px; border-radius: 8px; font-weight: bold; font-size: 12px; }
    .badge-amarelo { background: #d97706; color: white; padding: 3px 9px; border-radius: 8px; font-weight: bold; font-size: 12px; }
    .badge-verde { background: #16a34a; color: white; padding: 3px 9px; border-radius: 8px; font-weight: bold; font-size: 12px; }
</style>
""", unsafe_allow_html=True)

HASH_FORN = hashlib.sha256(b"fracisco2003").hexdigest()
auth_db = sqlite3.connect("contas_lojas_v2.db", check_same_thread=False)
auth_db.execute("CREATE TABLE IF NOT EXISTS contas (email_tel TEXT PRIMARY KEY, nome_loja TEXT, senha_hash TEXT, db_path TEXT, plano TEXT, expira TEXT, bloq INTEGER)")
auth_db.execute("CREATE TABLE IF NOT EXISTS chaves_usadas (chave TEXT PRIMARY KEY, dias INTEGER, usada_em TEXT)")
auth_db.commit()

if "loja_user" not in st.session_state:
    st.session_state.loja_user = None

if not st.session_state.loja_user:
    st.markdown('<div class="hero-loja"><h2 style="margin:0;">🏪 POS Comercial V2 Pro MZ</h2><p style="margin:4px 0 0 0;color:#fde68a;">Sistema Inteligente de Vendas, Stock por Cores, Caixas & Impressão Térmica (Online & Offline)</p></div>', unsafe_allow_html=True)
    _, col_m, _ = st.columns((1, 1.8, 1))
    with col_m:
        with st.container(border=True):
            t_in, t_reg = st.tabs(("🔑 Entrar na Minha Loja", "📝 Registar Nova Conta"))
            with t_in:
                u_id = st.text_input("E-mail (Gmail) ou Telemóvel:", placeholder="Ex: loja@gmail.com ou 841234567")
                u_pw = st.text_input("Senha da Conta:", type="password")
                if st.button("➡️ Entrar no Sistema", use_container_width=True):
                    k = u_id.strip().lower()
                    h = hashlib.sha256(u_pw.strip().encode()).hexdigest()
                    row = auth_db.execute("SELECT email_tel, nome_loja, db_path FROM contas WHERE email_tel=? AND senha_hash=?", (k, h)).fetchone()
                    if row:
                        st.session_state.loja_user = {"id": row, "nome": row, "db": row}
                        st.rerun()
                    else:
                        st.error("❌ E-mail/Telemóvel ou senha incorretos.")
            with t_reg:
                r_nome = st.text_input("Nome da Loja / Empresa:*", placeholder="Ex: Ferragens & Electrónica Tonny")
                r_id = st.text_input("Seu E-mail (Gmail) ou Telemóvel:*", placeholder="Ex: tonny@gmail.com")
                r_pw = st.text_input("Senha de Acesso da Loja (mín. 4 dígitos):*", type="password")
                r_dono = st.text_input("PIN Secreto do Gerente/Dono (para editar stock e cancelar recibos):*", value="1234", type="password")
                if st.button("✅ Criar Conta da Loja Agora", use_container_width=True):
                    k = r_id.strip().lower()
                    if not r_nome.strip() or not k or len(r_pw.strip()) < 4:
                        st.warning("⚠️ Preencha todos os campos (senha mínimo 4 caracteres).")
                    elif auth_db.execute("SELECT 1 FROM contas WHERE email_tel=?", (k,)).fetchone():
                        st.error("⚠️ Esta conta já existe. Use a aba 'Entrar na Minha Loja'.")
                    else:
                        slug = re.sub(r'[^a-z0-9]', '_', k)[:24]
                        db_f = f"loja_{slug}.db"
                        h = hashlib.sha256(r_pw.strip().encode()).hexdigest()
                        exp_ini = (date.today() + timedelta(days=7)).isoformat()
                        auth_db.execute("INSERT INTO contas VALUES (?,?,?,?,?,?,0)", (k, r_nome.strip(), h, db_f, "Teste Grátis (7 Dias)", exp_ini))
                        auth_db.commit()
                        c_init = sqlite3.connect(db_f)
                        c_init.execute("CREATE TABLE IF NOT EXISTS cfg (id INTEGER PRIMARY KEY, nome_loja TEXT, nuit TEXT, endereco TEXT, whatsapp TEXT, pin_dono TEXT, midia_path TEXT, midia_tipo TEXT)")
                        c_init.execute("INSERT INTO cfg VALUES (1, ?, '400000000', 'Maputo / Matola', '+258 84 000 0000', ?, '', '')", (r_nome.strip(), r_dono.strip() or "1234"))
                        c_init.commit(); c_init.close()
                        st.session_state.loja_user = {"id": k, "nome": r_nome.strip(), "db": db_f}
                        st.rerun()
    st.stop()