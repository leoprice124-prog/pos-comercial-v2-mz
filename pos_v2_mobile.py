import streamlit as st
import sqlite3, hashlib, re, os, urllib.parse, random, string
import pandas as pd
import streamlit.components.v1 as components
from datetime import datetime, date, timedelta

st.set_page_config(page_title="POS Comercial V2 Pro MZ", page_icon="🏪", layout="wide")
st.markdown('''<style>.stButton>button{min-height:46px;font-weight:bold;border-radius:10px;}.hero-loja{background:linear-gradient(135deg,#0f172a,#1e293b 55%,#b45309);padding:16px;border-radius:14px;color:#fff;border:1px solid #f59e0b;margin-bottom:12px;}.b-verm{background:#dc2626;color:#fff;padding:3px 9px;border-radius:8px;font-weight:bold;font-size:12px;}.b-amar{background:#d97706;color:#fff;padding:3px 9px;border-radius:8px;font-weight:bold;font-size:12px;}.b-verd{background:#16a34a;color:#fff;padding:3px 9px;border-radius:8px;font-weight:bold;font-size:12px;}</style>''', unsafe_allow_html=True)
HASH_FORN = hashlib.sha256(b"fracisco2003").hexdigest()
def _norm_id(v):
    s = re.sub(r'\s+', '', str(v or '')).lower()
    if s.startswith('+258'): s = s[4:]
    elif s.startswith('258') and len(s) >= 11: s = s[3:]
    return s
auth_db = sqlite3.connect("contas_lojas_v2.db", check_same_thread=False)
auth_db.execute("CREATE TABLE IF NOT EXISTS contas (email_tel TEXT PRIMARY KEY, nome_loja TEXT, senha_hash TEXT, db_path TEXT, plano TEXT, expira TEXT, bloq INTEGER)")
auth_db.execute("CREATE TABLE IF NOT EXISTS chaves_usadas (chave TEXT PRIMARY KEY, dias INTEGER, usada_em TEXT)")
auth_db.execute("CREATE TABLE IF NOT EXISTS convites_temp (chave TEXT PRIMARY KEY, dias_conta INTEGER, expira_convite TEXT, usado INTEGER)")
auth_db.commit()
if "loja_user" not in st.session_state: st.session_state.loja_user = None
if not st.session_state.loja_user:
    st.markdown('<div class="hero-loja"><h2 style="margin:0;">🏪 POS Comercial V2 Pro MZ</h2><p style="margin:4px 0 0 0;color:#fde68a;">Vendas Mobile, Stock por Cores, Caixas & Impressão Térmica</p></div>', unsafe_allow_html=True)
    _, col_m, _ = st.columns((1, 1.8, 1))
    with col_m:
        with st.container(border=True):
            t_in, t_reg = st.tabs(("🔑 Entrar na Minha Loja", "📝 Registar Nova Conta"))
            with t_in:
                if "cap_in" not in st.session_state: st.session_state.cap_in = (random.randint(1, 9), random.randint(1, 9))
                _ca1, _ca2 = st.session_state.cap_in
                u_id = st.text_input("E-mail (Gmail) ou Telemóvel:", key="lg_uid")
                u_pw = st.text_input("Senha:", type="password", key="lg_upw")
                u_cap = st.number_input(f"🤖 Verificação Anti-Robô: Quanto é {_ca1} + {_ca2}?", min_value=0, max_value=30, value=0, key="lg_cap")
                if st.button("➡️ Entrar no Sistema", width='stretch'):
                    if int(u_cap) != (_ca1 + _ca2): st.error("🤖 Resposta anti-robô incorreta."); st.session_state.cap_in = (random.randint(1, 9), random.randint(1, 9))
                    else:
                        _k_in = _norm_id(u_id); _pw_raw = u_pw.strip(); _h_in = hashlib.sha256(_pw_raw.encode()).hexdigest()
                        row = auth_db.execute("SELECT email_tel, nome_loja, db_path, senha_hash FROM contas WHERE email_tel=?", (_k_in,)).fetchone()
                        ok_op = bool(row and row[3] == _h_in); ok_ger = False
                        if row and not ok_op:
                            try:
                                _cg = sqlite3.connect(str(row[2])); _rg = _cg.execute("SELECT pin_dono FROM cfg WHERE id=1").fetchone(); _cg.close()
                                ok_ger = bool(_rg and _rg[0] and str(_rg[0]).strip() == _pw_raw)
                            except Exception: ok_ger = False
                        if ok_op or ok_ger:
                            _tk_s = "".join(random.choices("ABCDEFGHJKLMNPQRSTUVWXYZ23456789", k=24))
                            try: auth_db.execute("ALTER TABLE contas ADD COLUMN sessao_ativa TEXT DEFAULT ''")
                            except Exception: pass
                            _r_s = auth_db.execute("SELECT sessao_ativa FROM contas WHERE email_tel=?", (str(row[0]),)).fetchone()
                            _l_s = [x for x in str(_r_s[0] if _r_s else "").split("|") if x][-1:] + [_tk_s]
                            auth_db.execute("UPDATE contas SET sessao_ativa=? WHERE email_tel=?", ("|".join(_l_s), str(row[0]))); auth_db.commit()
                            st.session_state.loja_user = {"id": str(row[0]), "nome": str(row[1]), "db": str(row[2]), "tk": _tk_s}
                            st.session_state.modo_gerente = ok_ger; st.rerun()
                        else: st.error("❌ E-mail/Telemóvel ou senha incorretos.")
            with t_reg:
                r_nome, r_id = st.text_input("Nome da Loja:*"), st.text_input("E-mail (Gmail) ou Telemóvel:*")
                r_pw, r_dono = st.text_input("Senha da Loja (mín. 4 dígitos):*", type="password"), st.text_input("PIN Gerente/Dono:*", value="", type="password")
                if "cap_reg" not in st.session_state: st.session_state.cap_reg = (random.randint(1, 9), random.randint(1, 9))
                _cr1, _cr2 = st.session_state.cap_reg
                r_chave = st.text_input("🔑 Chave de Autorização do Fornecedor:*", type="password", placeholder="Peça ao suporte: +258 84 570 7294")
                r_cap = st.number_input(f"🤖 Verificação Anti-Robô: Quanto é {_cr1} + {_cr2}?", min_value=0, max_value=30, value=0, key="rg_cap")
                if st.button("✅ Validar Chave e Criar Loja", width='stretch'):
                    k, cu = _norm_id(r_id), r_chave.strip().upper()
                    ok_f = (hashlib.sha256(r_chave.strip().lower().encode()).hexdigest() == HASH_FORN) or (len(cu) >= 9 and cu.startswith(("TESTE7-","LEO7-","LEO30-","LEO60-","LEO90-","VITAL-")) and not auth_db.execute("SELECT 1 FROM chaves_usadas WHERE chave=?", (cu,)).fetchone())
                    if not ok_f: st.error("⛔ Chave inválida ou já usada! Contacte: +258 84 570 7294.")
                    elif int(r_cap) != (_cr1 + _cr2): st.error("🤖 Verificação anti-robô incorreta."); st.session_state.cap_reg = (random.randint(1, 9), random.randint(1, 9))
                    elif not r_nome.strip() or not k or len(r_pw.strip()) < 4 or len(r_dono.strip()) < 4: st.warning("⚠️ Preencha todos os campos (Senha e PIN do Gerente mínimo 4 dígitos).")
                    elif auth_db.execute("SELECT 1 FROM contas WHERE email_tel=? OR LOWER(TRIM(nome_loja))=?", (k, r_nome.strip().lower())).fetchone(): st.error("⛔ Esta conta já está registada! Não é possível criar duas contas com os mesmos dados. Use a aba Entrar.")
                    else:
                        db_f = f"loja_{re.sub(r'[^a-z0-9]', '_', k)}.db"
                        d_ini = 36500 if (hashlib.sha256(r_chave.strip().lower().encode()).hexdigest() == HASH_FORN or cu.startswith("VITAL-")) else (30 if cu.startswith("LEO30-") else (60 if cu.startswith("LEO60-") else (90 if cu.startswith("LEO90-") else 7)))
                        pl_ini = "Vitalício Pro" if d_ini > 3000 else f"Ativo ({d_ini} Dias)"
                        if cu and hashlib.sha256(r_chave.strip().lower().encode()).hexdigest() != HASH_FORN: auth_db.execute("INSERT OR IGNORE INTO chaves_usadas VALUES (?,?,?)", (cu, d_ini, date.today().isoformat()))
                        auth_db.execute("INSERT INTO contas (email_tel, nome_loja, senha_hash, db_path, plano, expira, bloq) VALUES (?,?,?,?,?,?,0)", (k, r_nome.strip(), hashlib.sha256(r_pw.strip().encode()).hexdigest(), db_f, pl_ini, (date.today()+timedelta(days=d_ini)).isoformat())); auth_db.commit()
                        _ci = sqlite3.connect(db_f); _ci.execute("CREATE TABLE IF NOT EXISTS cfg (id INTEGER PRIMARY KEY, nome_loja TEXT, nuit TEXT, endereco TEXT, whatsapp TEXT, pin_dono TEXT, midia_path TEXT, midia_tipo TEXT, rodape TEXT, tam_rec TEXT)"); _ci.execute("INSERT OR REPLACE INTO cfg (id, nome_loja, nuit, endereco, whatsapp, pin_dono, midia_path, midia_tipo, rodape, tam_rec) VALUES (1,?,'400000000','Maputo / Matola','+258 84 000 0000',?,'','','Obrigado pela preferência! Volte Sempre.','58mm')", (r_nome.strip(), r_dono.strip())); _ci.commit(); _ci.close(); st.session_state.loja_user = {"id": k, "nome": r_nome.strip(), "db": db_f}; st.rerun()
    st.stop()
usr = st.session_state.loja_user
if isinstance(usr["id"], (tuple, list)): usr["id"] = usr["id"][0]
acc_nome, DB_LOJA, acc_plano, acc_exp, acc_bloq = auth_db.execute("SELECT nome_loja, db_path, plano, expira, bloq FROM contas WHERE email_tel=?", (usr["id"],)).fetchone()
dias_rest = (date.fromisoformat(acc_exp) - date.today()).days
conn = sqlite3.connect(DB_LOJA, check_same_thread=False)
conn.execute("CREATE TABLE IF NOT EXISTS atendentes_cx (caixa TEXT PRIMARY KEY, nome_atendente TEXT)")
conn.execute("INSERT OR IGNORE INTO atendentes_cx VALUES ('Caixa 1', 'Atendente 1'), ('Caixa 2', 'Atendente 2'), ('Caixa 3', 'Atendente 3')")
conn.commit()
conn.execute("CREATE TABLE IF NOT EXISTS cfg (id INTEGER PRIMARY KEY, nome_loja TEXT, nuit TEXT, endereco TEXT, whatsapp TEXT, pin_dono TEXT, midia_path TEXT, midia_tipo TEXT)")
conn.execute("CREATE TABLE IF NOT EXISTS produtos (id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT, nome TEXT, categoria TEXT, preco_custo REAL, preco_un REAL, preco_gr REAL, qtd_cx INTEGER, stock REAL, stock_min REAL)")
conn.execute("CREATE TABLE IF NOT EXISTS vendas (id INTEGER PRIMARY KEY AUTOINCREMENT, data_hora TEXT, data_dia TEXT, cliente TEXT, itens TEXT, total REAL, lucro REAL, pag TEXT, status TEXT, tel TEXT)")
conn.execute("CREATE TABLE IF NOT EXISTS historico_precos (id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT, produto TEXT, preco_ant REAL, preco_novo REAL, data_hora TEXT)")
for ck in ["ALTER TABLE kits ADD COLUMN custo_cx REAL DEFAULT 0", "ALTER TABLE kit_pecas ADD COLUMN custo_avulso REAL DEFAULT 0"]:
    try: conn.execute(ck); conn.commit()
    except Exception: pass
conn.execute("CREATE TABLE IF NOT EXISTS kits (id INTEGER PRIMARY KEY AUTOINCREMENT, nome_cx TEXT, preco_cx REAL, qtd_cx INTEGER)")
conn.execute("CREATE TABLE IF NOT EXISTS kit_pecas (id INTEGER PRIMARY KEY AUTOINCREMENT, kit_id INTEGER, peca TEXT, qtd_na_cx INTEGER, preco_avulso REAL, stock_avulso INTEGER)")
conn.execute("INSERT OR IGNORE INTO cfg (id, nome_loja, nuit, endereco, whatsapp, pin_dono, midia_path, midia_tipo) VALUES (1,?,'400000000','Maputo / Matola','+258 84 000 0000','','','')", (acc_nome,)); conn.commit()
for _cx_sql in ["ALTER TABLE cfg ADD COLUMN rodape TEXT DEFAULT 'Obrigado pela preferência! Volte Sempre.'", "ALTER TABLE cfg ADD COLUMN tam_rec TEXT DEFAULT '58mm'", "ALTER TABLE vendas ADD COLUMN caixa TEXT DEFAULT 'Caixa 1'"]:
    try: conn.execute(_cx_sql); conn.commit()
    except Exception: pass
l_nome, l_nuit, l_end, l_wa, pin_dono, midia_path, midia_tipo = conn.execute("SELECT nome_loja, nuit, endereco, whatsapp, pin_dono, midia_path, midia_tipo FROM cfg WHERE id=1").fetchone()

if acc_bloq == 1 or (dias_rest < 0 and "Vitalício" not in acc_plano):
    st.error("🔒 **LICENÇA EXPIRADA.** Contacte: **+258 84 570 7294**.")
    ch_in = st.text_input("🔑 Chave:", type="password")
    if st.button("✅ ATIVAR"):
        ch = ch_in.strip(); cu = ch.upper()
        if hashlib.sha256(ch.lower().encode()).hexdigest() == HASH_FORN: auth_db.execute("UPDATE contas SET plano='Vitalício Pro', expira='2099-12-31', bloq=0 WHERE email_tel=?", (usr["id"],)); auth_db.commit(); st.rerun()
        d_add = 7 if cu.startswith("LEO7-") else (30 if cu.startswith("LEO30-") else (60 if cu.startswith("LEO60-") else (90 if cu.startswith("LEO90-") else 0)))
        if d_add > 0 and len(cu) >= 9 and not auth_db.execute("SELECT 1 FROM chaves_usadas WHERE chave=?", (cu,)).fetchone():
            auth_db.execute("INSERT INTO chaves_usadas VALUES (?,?,?)", (cu, d_add, date.today().isoformat())); auth_db.execute("UPDATE contas SET plano=?, expira=?, bloq=0 WHERE email_tel=?", (f"Mensal ({d_add} Dias)", (date.today()+timedelta(days=d_add)).isoformat(), usr["id"])); auth_db.commit(); st.rerun()
    st.stop()
if "modo_gerente" not in st.session_state: st.session_state.modo_gerente = False
top1, top2, top3 = st.columns((2.5, 1.5, 1))
top1.markdown(f'<div class="hero-loja"><h3 style="margin:0;">🏪 {l_nome}</h3><small>NUIT: {l_nuit} • {l_end} • {acc_plano}</small></div>', unsafe_allow_html=True)
with top2:
    if not st.session_state.modo_gerente:
        pin_in = st.text_input("🔐 PIN Gerente / Dono:", type="password")
        if st.button("🔓 Entrar Gerente/Dono"):
            if pin_in.strip() == pin_dono or hashlib.sha256(pin_in.strip().lower().encode()).hexdigest() == HASH_FORN: st.session_state.modo_gerente = True; st.rerun()
            else: st.error("❌ PIN incorreto.")
    else:
        st.success("👑 **GERENTE / DONO ATIVO**")
        if st.button("🔒 Voltar a Operador"): st.session_state.modo_gerente = False; st.rerun()
with top3:
    if st.button("🚪 Sair da Conta"): st.session_state.loja_user = None; st.session_state.modo_gerente = False; st.rerun()

if midia_path and os.path.exists(midia_path):
    if midia_tipo == "video": st.video(midia_path)
    else: st.image(midia_path, width='stretch')

if "car" not in st.session_state: st.session_state.car = []
aba_v, aba_cot, aba_inv, aba_rel, aba_rec, aba_cfg = st.tabs(("🛒 Balcão (3 Caixas)", "📝 Cotações", "📦 Stock & Kits 🔴🟡🟢", "📈 Relatório (Dia/Sem/Mês)", "🧾 Recibos", "⚙️ Config & Backup"))
with aba_v:
    with st.form("f_scanner_bar", clear_on_submit=True):
        sc1, sc2 = st.columns((3, 1))
        cs = sc1.text_input("📷 Scanner Código de Barras (Bippar ou Digitar):")
        if sc2.form_submit_button("⚡ Bip") and cs.strip():
            r = conn.execute("SELECT id, nome, preco_un, preco_custo, stock FROM produtos WHERE UPPER(TRIM(codigo))=?", (cs.strip().upper(),)).fetchone()
            if r and float(r[4]) >= 1:
                cx = st.session_state.get("cx_sel_atual", "Caixa 1")
                st.session_state.setdefault(f"car_{cx}", []).append({"pid": int(r[0]), "nome": r[1], "modo": "Unid", "qtd": 1, "ub": 1, "pu": float(r[2]), "tot": float(r[2]), "lucro": float(r[2])-float(r[3])})
                st.session_state.car = st.session_state[f"car_{cx}"]; st.toast(f"⚡ {r[1]} adicionado!"); st.rerun()
            elif r: st.error("⚠️ Sem stock!")
            else: st.warning("🔍 Código não encontrado.")
    _rcx = conn.execute("SELECT rodape, tam_rec FROM cfg WHERE id=1").fetchone()
    _msg_rodape = _rcx[0] if (_rcx and _rcx[0]) else "Obrigado pela preferência! Volte Sempre."
    _tam_rec = _rcx[1] if (_rcx and _rcx[1]) else "58mm"
    _css_larg = "58mm" if "58" in _tam_rec else ("80mm" if "80" in _tam_rec else "190mm")
    _cx1, _cx2 = st.columns((1.5, 2))
    _caixa_ativa = _cx1.radio("🖥️ Caixa Ativa:", ("Caixa 1", "Caixa 2", "Caixa 3"), horizontal=True, key="radio_cx_balcao"); st.session_state["cx_sel_atual"] = _caixa_ativa
    _cx2.caption(f"🖨️ Papel: **{_tam_rec}** • Rodapé: *{_msg_rodape}*")
    if f"car_{_caixa_ativa}" not in st.session_state: st.session_state[f"car_{_caixa_ativa}"] = []
    st.session_state.car = st.session_state[f"car_{_caixa_ativa}"]
    df_p = pd.read_sql_query("SELECT * FROM produtos WHERE stock > 0 ORDER BY nome", conn)
    _cats_disp = ["Todas"] + sorted([str(x) for x in df_p["categoria"].dropna().unique() if str(x).strip()])
    _cat_sel = st.radio("🗂️ Filtrar Categoria:", _cats_disp, horizontal=True, key="bal_cat_f")
    if _cat_sel != "Todas": df_p = df_p[df_p["categoria"] == _cat_sel].copy()
    _r_at = conn.execute("SELECT nome_atendente FROM atendentes_cx WHERE caixa=?", (_caixa_ativa,)).fetchone()
    _nome_atendente = _r_at[0] if (_r_at and _r_at[0]) else _caixa_ativa
    if df_p.empty: st.info("📦 Sem stock. O **Gerente / Dono** deve adicionar produtos na aba **📦 Inventário & Stock**.")
    else:
        cod_dig = st.text_input("🔍 Escrever / Bippar Código do Produto:", placeholder="Digite o código...").strip().upper()
        df_p["lbl"] = df_p.apply(lambda r: f"[{r['codigo']}] {r['nome']} | Unid: {r['preco_un']:,.0f} MT | Cx: {r['preco_gr']:,.0f} MT (Stock: {r['stock']:g})" if str(r['codigo']).strip() else f"{r['nome']} | Unid: {r['preco_un']:,.0f} MT (Stock: {r['stock']:g})", axis=1)
        lista_lbl = df_p["lbl"].tolist(); idx_sel = 0
        if cod_dig:
            ach = df_p[df_p["codigo"].fillna("").str.upper() == cod_dig]
            if not ach.empty: idx_sel = lista_lbl.index(ach.iloc[0]["lbl"]); st.success(f"✅ Encontrado: **{ach.iloc[0]['nome']}**")
        c1, c2, c3 = st.columns((2.5, 1, 1))
        esc_lbl = c1.selectbox("Produto:", lista_lbl, index=idx_sel); row_p = df_p[df_p["lbl"] == esc_lbl].iloc[0]
        modo_v, qtd_v = c2.radio("Modo:", ("Unidade", "Grosso"), horizontal=True), c3.number_input("Qtd:", 1, value=1)
        if st.button("➕ Adicionar ao Carrinho"):
            ub = qtd_v if modo_v == "Unidade" else qtd_v * max(1, int(row_p["qtd_cx"]))
            pu = float(row_p["preco_un"]) if modo_v == "Unidade" else float(row_p["preco_gr"])
            if ub > float(row_p["stock"]): st.error("⚠️ Stock insuficiente!")
            else: st.session_state.car.append({"pid": int(row_p["id"]), "nome": row_p["nome"], "modo": modo_v, "qtd": qtd_v, "ub": ub, "pu": pu, "tot": pu * qtd_v, "lucro": (pu * qtd_v) - (float(row_p["preco_custo"]) * ub)}); st.rerun()
    if st.session_state.car:
        st.dataframe(pd.DataFrame(st.session_state.car)[["nome", "modo", "qtd", "pu", "tot"]], width='stretch', hide_index=True)
        _rm1, _rm2 = st.columns((3, 1))
        _idx_rm = _rm1.selectbox("Remover item errado:", range(len(st.session_state.car)), format_func=lambda x: f"{x+1}. {st.session_state.car[x]['nome']} ({st.session_state.car[x]['qtd']}x)", key="sel_rm_car")
        if _rm2.button("🗑️ Remover", key="btn_rm_car", width='stretch'):
            st.session_state[f"car_{_caixa_ativa}"].pop(int(_idx_rm)); st.session_state.car = st.session_state[f"car_{_caixa_ativa}"]; st.rerun()
        sub, luc_tot = sum(i["tot"] for i in st.session_state.car), sum(i["lucro"] for i in st.session_state.car)
        f1, f2, f3 = st.columns(3); desc = f1.number_input("Desconto (MT):", 0.0, float(sub), 0.0); tot_f = max(0.0, sub - desc)
        f2.metric("💰 TOTAL", f"{tot_f:,.2f} MT"); pag = f3.selectbox("Pagamento:", ("Dinheiro", "M-Pesa", "e-Mola", "Cartão (POS)", "Fiado"))
        cli = st.text_input("Cliente:", "Consumidor Final"); troco = max(0.0, st.number_input("Valor Entregue:", 0.0, value=float(tot_f)) - tot_f) if pag == "Dinheiro" else 0.0
        if pag == "Dinheiro": st.success(f"💵 Troco: **{troco:,.2f} MT**")
        b1, b2 = st.columns(2)
        if b1.button("✅ FINALIZAR VENDA"):
            for it in st.session_state.car:
                if it.get("tipo_item") == "kit_cx": conn.execute("UPDATE kits SET qtd_cx = qtd_cx - ? WHERE id = ?", (it["qtd"], it["pid"]))
                elif it.get("tipo_item") == "kit_pc": conn.execute("UPDATE kit_pecas SET stock_avulso = stock_avulso - ? WHERE id = ?", (it["qtd"], it["pid"]))
                else: conn.execute("UPDATE produtos SET stock = stock - ? WHERE id = ?", (it["ub"], it["pid"]))
            res = "\n".join([f"- {i['qtd']}x {i['nome']} ({i['modo']}): {i['tot']:,.2f} MT" for i in st.session_state.car]); res_curto = ", ".join([f"{i['qtd']}x {i['nome']}" for i in st.session_state.car]); ag = datetime.now().strftime("%d/%m/%Y %H:%M:%S"); _at_full = f"{_nome_atendente} ({_caixa_ativa})"
            try: conn.execute("ALTER TABLE vendas ADD COLUMN atendente TEXT DEFAULT 'Caixa 1'")
            except Exception: pass
            conn.execute("INSERT INTO vendas (data_hora, data_dia, cliente, itens, total, lucro, pag, status, tel, atendente) VALUES (?,?,?,?,?,?,?,?,?,?)", (ag, date.today().isoformat(), cli, res_curto, tot_f, luc_tot - desc, pag, "Ativa", "", _at_full)); conn.commit()
            st.session_state.auto_imp_rec = True; st.session_state.rec_txt = f"================================\n{l_nome.upper()}\nData/Hora: {ag}\nAtendente: {_at_full}\nCliente: {cli}\n================================\n{res}\n--------------------------------\nSubtotal: {sub:,.2f} MT\nDesconto: {desc:,.2f} MT\nTOTAL A PAGAR: {tot_f:,.2f} MT\nPagamento: {pag} | Troco: {troco:,.2f} MT\n================================\n{_msg_rodape}\n"; st.session_state[f"car_{_caixa_ativa}"] = []; st.session_state.car = []; st.rerun()
        if b2.button("🗑️ Limpar"): st.session_state[f"car_{_caixa_ativa}"] = []; st.session_state.car = []; st.rerun()
    if "rec_txt" in st.session_state:
        _js_auto = f"setTimeout(function(){{var f=document.createElement('iframe');f.style.display='none';document.body.appendChild(f);f.contentWindow.document.write('<pre style=font-family:monospace;font-size:12px;width:{_css_larg}>{esc_r}</pre>');f.contentWindow.print();}}, 250);" if st.session_state.pop("auto_imp_rec", False) else ""; components.html(f"<script>{_js_auto}</script><button onclick=\"var f=document.createElement('iframe');f.style.display='none';document.body.appendChild(f);f.contentWindow.document.write('<pre style=font-family:monospace;font-size:12px;width:{_css_larg}>{esc_r}</pre>');f.contentWindow.print();\" style=\"width:100%;padding:12px;background:#f59e0b;color:#000;font-weight:bold;border:none;border-radius:10px;cursor:pointer;\">🖨️ IMPRIMIR RECIBO (USB / BLUETOOTH)</button>", height=55)
        _js_auto = "setTimeout(function(){var f=document.createElement(\'iframe\');f.style.display=\'none\';document.body.appendChild(f);f.contentWindow.document.write(\'<pre style=font-family:monospace;font-size:12px;width:{_css_larg}>{esc_r}</pre>\');f.contentWindow.print();}, 250);" if st.session_state.pop("auto_imp_rec", False) else ""; components.html(f'<script>{_js_auto}</script><button onclick="var f=document.createElement(\'iframe\');f.style.display=\'none\';document.body.appendChild(f);f.contentWindow.document.write(\'<pre style=font-family:monospace;font-size:12px;width:{_css_larg}>{esc_r}</pre>\');f.contentWindow.print();" style="width:100%;padding:12px;background:#f59e0b;color:#000;font-weight:bold;border:none;border-radius:10px;cursor:pointer;">🖨️ IMPRIMIR RECIBO (USB / BLUETOOTH)</button>', height=55)
        st.link_button("📲 Enviar WhatsApp", f"https://wa.me{urllib.parse.quote(st.session_state.rec_txt)}")
    with st.expander("🎁 Vender Caixas / Kits & Acessórios Restantes (GOtv)", expanded=True):
        _ka = conn.execute("SELECT id, nome_cx, preco_cx, qtd_cx, COALESCE(custo_cx,0) FROM kits").fetchall()
        if not _ka: st.caption("Nenhuma caixa/kit cadastrada ainda.")
        else:
            _c1, _c2 = st.columns((1.1, 1.4))
            with _c1:
                _ks = _c1.selectbox("Caixa / Kit:", _ka, format_func=lambda x: f"{x[1]} — {x[2]:,.0f} MT ({x[3]} cx)", key="bal_ks")
                if _c1.button("🛒 Vender Caixa Fechada", key="bal_vcx", width='stretch') and _ks[3] > 0:
                    st.session_state[f"car_{_caixa_ativa}"].append({"tipo_item": "kit_cx", "pid": int(_ks[0]), "nome": _ks[1], "modo": "Caixa", "qtd": 1, "ub": 1, "pu": float(_ks[2]), "tot": float(_ks[2]), "lucro": float(_ks[2])-float(_ks[4])}); st.session_state.car = st.session_state[f"car_{_caixa_ativa}"]; st.rerun()
                if _c1.button("🔓 Abrir 1 Caixa (+Acessórios)", key="bal_ab", width='stretch') and _ks[3] > 0:
                    conn.execute("UPDATE kits SET qtd_cx = qtd_cx - 1 WHERE id=?", (_ks[0],))
                    for _pid, _qp in conn.execute("SELECT id, qtd_na_cx FROM kit_pecas WHERE kit_id=?", (_ks[0],)).fetchall(): conn.execute("UPDATE kit_pecas SET stock_avulso = stock_avulso + ? WHERE id=?", (_qp, _pid))
                    conn.commit(); st.rerun()
            with _c2:
                st.markdown(f"**📦 Acessórios Restantes de: {_ks[1]}**")
                _pcs = conn.execute("SELECT id, peca, preco_avulso, stock_avulso, COALESCE(custo_avulso,0) FROM kit_pecas WHERE kit_id=? AND stock_avulso > 0", (_ks[0],)).fetchall()
                if not _pcs: st.info(f"🔒 Nenhuma peça aberta de **{_ks[1]}**. Clique em **🔓 Abrir 1 Caixa** ao lado.")
                else:
                    for _rp in _pcs:
                        _a1, _a2 = st.columns((2.2, 1))
                        _a1.success(f"**{_rp[1]}** — **{_rp[2]:,.0f} MT** | Restam: **{int(_rp[3])}**")
                        if _a2.button("🛒 Carrinho", key=f"bal_pc_{_rp[0]}", width='stretch'):
                            st.session_state[f"car_{_caixa_ativa}"].append({"tipo_item": "kit_pc", "pid": int(_rp[0]), "nome": f"{_rp[1]} ({_ks[1]})", "modo": "Peça", "qtd": 1, "ub": 1, "pu": float(_rp[2]), "tot": float(_rp[2]), "lucro": float(_rp[2])-float(_rp[4])}); st.session_state.car = st.session_state[f"car_{_caixa_ativa}"]; st.rerun()
with aba_cot:
    st.subheader("📝 Gerar Cotação / Orçamento (Não Baixa Stock)")
    df_pc = pd.read_sql_query("SELECT * FROM produtos ORDER BY nome", conn)
    if df_pc.empty: st.info("Cadastre produtos no Stock primeiro.")
    else:
        cc1, cc2, cc3 = st.columns((2, 1, 1))
        p_cot = cc1.selectbox("Produto:", df_pc["nome"].tolist(), key="sel_p_cot")
        rc_p = df_pc[df_pc["nome"] == p_cot].iloc[0]
        q_cot = cc2.number_input("Qtd:", 1, value=1, key="q_cot")
        cli_cot = cc3.text_input("Cliente:", value="Cliente", key="cli_cot")
        tot_cot = float(rc_p["preco_un"]) * q_cot
        txt_cot = f"=== COTAÇÃO / ORÇAMENTO ===\n{l_nome.upper()} (NUIT: {l_nuit})\nData: {datetime.now().strftime('%d/%m/%Y')} | Cliente: {cli_cot}\nItem: {q_cot}x {p_cot} @ {float(rc_p['preco_un']):,.2f} MT\nTOTAL ORÇADO: {tot_cot:,.2f} MT\n==========================="
        st.code(txt_cot)
        bc1, bc2 = st.columns(2)
        bc1.link_button("📲 Enviar Cotação WhatsApp", f"https://wa.me{urllib.parse.quote(txt_cot)}")
        if bc2.button("✅ Converter em Venda Real"):
            if float(rc_p["stock"]) < q_cot: st.error("⚠️ Stock insuficiente!")
            else:
                conn.execute("UPDATE produtos SET stock = stock - ? WHERE id = ?", (q_cot, int(rc_p["id"])))
                conn.execute("INSERT INTO vendas (data_hora, data_dia, cliente, itens, total, lucro, pag, status, tel) VALUES (?,?,?,?,?,?,?,?,?)", (datetime.now().strftime("%d/%m/%Y %H:%M"), date.today().isoformat(), cli_cot, f"{q_cot}x {p_cot} (Cotação)", tot_cot, (float(rc_p["preco_un"])-float(rc_p["preco_custo"]))*q_cot, "Dinheiro", "Ativa", ""))
                conn.commit(); st.success("🎉 Cotação convertida em venda!"); st.rerun()

with aba_rel:
    st.subheader("📈 Desempenho: Diário, Semanal & Mensal")
    try: conn.execute("ALTER TABLE vendas ADD COLUMN atendente TEXT DEFAULT 'Caixa 1'")
    except Exception: pass
    df = pd.read_sql_query("SELECT id AS Recibo, data_hora AS Data_Hora, COALESCE(atendente,'Caixa 1') AS Atendente_Caixa, data_dia, cliente AS Cliente, itens AS Itens, total AS Total_MT, lucro AS Lucro_MT, pag AS Pagamento, status AS Estado FROM vendas ORDER BY id DESC", conn)
    if df.empty: st.info("Sem vendas ainda.")
    else:
        at = df[df["Estado"] == "Ativa"].copy(); hj = date.today().isoformat(); sm = (date.today()-timedelta(days=7)).isoformat(); ms = date.today().strftime("%Y-%m")
        vd, vs, vm = at[at["data_dia"]==hj], at[at["data_dia"]>=sm], at[at["data_dia"].str.startswith(ms, na=False)]
        P_LUCRO = 0; P_KIT = 1; vl = st.session_state.modo_gerente
        c1, c2, c3 = st.columns(3)
        c1.metric("📅 Hoje (Diário)", f"{vd['Total_MT'].sum():,.2f} MT", delta=f"Lucro: {vd['Lucro_MT'].sum():,.2f} MT" if vl else f"{len(vd)} vendas")
        c2.metric("📆 7 Dias (Semanal)", f"{vs['Total_MT'].sum():,.2f} MT", delta=f"Lucro: {vs['Lucro_MT'].sum():,.2f} MT" if vl else f"{len(vs)} vendas")
        c3.metric("🗓️ Mês Atual (Mensal)", f"{vm['Total_MT'].sum():,.2f} MT", delta=f"Lucro: {vm['Lucro_MT'].sum():,.2f} MT" if vl else f"{len(vm)} vendas")
        st.dataframe(df.drop(columns=["data_dia"]), width='stretch', hide_index=True)
with aba_inv:
    t_sm, t_sk, t_hp = st.tabs(("📦 Produtos & Semáforo 🔴🟡🟢", "🎁 Kits & Acessórios (GOtv)", "🕒 Histórico de Preços"))
    with t_sm:
        df_all = pd.read_sql_query("SELECT * FROM produtos ORDER BY stock ASC", conn)
        if not df_all.empty:
            df_all["lu"] = df_all["preco_un"] - df_all["preco_custo"]; df_all["lt"] = df_all["lu"] * df_all["stock"]
            m1, m2, m3 = st.columns(3); m1.metric("📦 Produtos", len(df_all)); m2.metric("💵 Custo Stock", f"{(df_all['preco_custo']*df_all['stock']).sum():,.2f} MT"); m3.metric("💰 Lucro Total Stock", f"{df_all['lt'].sum():,.2f} MT")
            for _, r in df_all.iterrows():
                sa, sm = float(r["stock"]), float(r["stock_min"]); bg = f"<span class='b-verm'>🔴 REPOR ({sa:g})</span>" if sa<=sm else (f"<span class='b-amar'>🟡 AVISO ({sa:g})</span>" if sa<=sm*2 else f"<span class='b-verd'>🟢 OK ({sa:g})</span>")
                st.markdown(f"**[{r['codigo']}] {r['nome']}** — Compra: **{r['preco_custo']:,.0f} MT** | Venda: **{r['preco_un']:,.0f} MT** | Lucro Unid: **{r['lu']:,.0f} MT** | Lucro Total: **{r['lt']:,.0f} MT** {bg}", unsafe_allow_html=True)
        if not st.session_state.modo_gerente: st.warning("🔒 PIN Gerente/Dono necessário para cadastrar ou alterar preços.")
        else:
            with st.form("f_add_p", clear_on_submit=True):
                c1, c2, c3 = st.columns((1, 2, 1)); pc, pn, pcat = c1.text_input("Código/Barras:*"), c2.text_input("Nome Produto:*"), c3.selectbox("Categoria:", ("Mercearia", "Electrónica", "Ferragens", "Bebidas", "Outros"))
                c4, c5, c6 = st.columns(3); pcu, pun, pgr = c4.number_input("Compra (MT):", 0.0, value=50.0), c5.number_input("Venda Unid (MT):*", 1.0, value=75.0), c6.number_input("Grosso:", 0.0, value=700.0)
                c7, c8, c9 = st.columns(3); pq, ps, pm = c7.number_input("Unid/Cx:", 1, value=12), c8.number_input("Stock:", 0.0, value=20.0), c9.number_input("Mínimo:", 0.0, value=5.0)
                if st.form_submit_button("💾 Guardar Produto") and pn.strip():
                    conn.execute("INSERT INTO produtos (codigo, nome, categoria, preco_custo, preco_un, preco_gr, qtd_cx, stock, stock_min) VALUES (?,?,?,?,?,?,?,?,?)", (pc.strip().upper(), pn.strip(), pcat, pcu, pun, pgr, int(pq), ps, pm)); conn.commit(); st.success(f"✅ Lucro Unid: {(pun-pcu):,.2f} MT | Lucro Total: {((pun-pcu)*ps):,.2f} MT"); st.rerun()
            if not df_all.empty:
                pe = st.selectbox("Alterar Preço/Produto:", df_all["nome"].tolist()); rp = df_all[df_all["nome"] == pe].iloc[0]
                with st.form("f_ed_p"):
                    e1, e2, e3, e4, e5 = st.columns(5); ec, ecu, eu, eg, es = e1.text_input("Código:", str(rp["codigo"])), e2.number_input("Compra:", 0.0, value=float(rp["preco_custo"])), e3.number_input("Venda Unid:", 0.0, value=float(rp["preco_un"])), e4.number_input("Grosso:", 0.0, value=float(rp["preco_gr"])), e5.number_input("Stock:", 0.0, value=float(rp["stock"]))
                    if st.form_submit_button("✅ Atualizar"): dt_ag=datetime.now().strftime("%d/%m/%Y %H:%M:%S"); conn.execute("INSERT INTO historico_precos (codigo,produto,preco_ant,preco_novo,data_hora) VALUES (?,?,?,?,?)",(ec.strip().upper(),pe,float(rp["preco_un"]),float(eu),dt_ag)) if float(rp["preco_un"])!=float(eu) else None; conn.execute("UPDATE produtos SET codigo=?,preco_custo=?,preco_un=?,preco_gr=?,stock=? WHERE id=?",(ec.strip().upper(),ecu,eu,eg,es,int(rp["id"]))); conn.commit(); st.rerun()
                    if st.form_submit_button("🗑️ Eliminar Produto"): conn.execute("DELETE FROM produtos WHERE id=?",(int(rp["id"]),)); conn.commit(); st.rerun()
    with t_sk:
        if st.session_state.modo_gerente:
            with st.form("f_kt", clear_on_submit=True):
                k1, k2, k3, k4 = st.columns((2, 1, 1, 1)); kn, kc_cx, kp, kq = k1.text_input("Caixa/Kit (Ex: GOtv):*"), k2.number_input("Compra Cx:", 0.0, value=650.0), k3.number_input("Venda Cx:", 1.0, value=900.0), k4.number_input("Qtd Cx:", 0, value=5)
                if st.form_submit_button("💾 Criar Caixa") and kn.strip(): conn.execute("INSERT INTO kits (nome_cx, preco_cx, qtd_cx, custo_cx) VALUES (?,?,?,?)", (kn.strip(), kp, int(kq), kc_cx)); conn.commit(); st.rerun()
            kl = conn.execute("SELECT id, nome_cx FROM kits").fetchall()
            if kl:
                with st.form("f_pc", clear_on_submit=True):
                    p1, p2, p3, p4, p5 = st.columns((2, 2, 1, 1, 1)); ks, pn, pq, pc_av, pp = p1.selectbox("Caixa:", kl, format_func=lambda x: x[1]), p2.text_input("Acessório:*"), p3.number_input("Qtd/Cx:", 1, value=1), p4.number_input("Compra:", 0.0, value=80.0), p5.number_input("Venda:", 1.0, value=150.0)
                    if st.form_submit_button("➕ Vincular Peça") and pn.strip(): conn.execute("INSERT INTO kit_pecas (kit_id, peca, qtd_na_cx, preco_avulso, stock_avulso, custo_avulso) VALUES (?,?,?,?,0,?)", (ks[0], pn.strip(), int(pq), pp, pc_av)); conn.commit(); st.rerun()
        ka = conn.execute("SELECT id, nome_cx, preco_cx, qtd_cx, COALESCE(custo_cx,0) FROM kits").fetchall()
        if ka:
            kv1, kv2 = st.columns((1.1, 1.4))
            with kv1:
                ksv = st.selectbox("1️⃣ Caixa / Kit:", ka, format_func=lambda x: f"{x[1]} — {x[2]:,.0f} MT ({x[3]} fechada(s))")
                if st.button("🛒 Vender Caixa Fechada", width='stretch') and ksv[3] > 0:
                    cx = st.session_state.get("cx_sel_atual", "Caixa 1"); st.session_state.setdefault(f"car_{cx}", []).append({"tipo_item": "kit_cx", "pid": int(ksv[0]), "nome": ksv[1], "modo": "Caixa", "qtd": 1, "ub": 1, "pu": float(ksv[2]), "tot": float(ksv[2]), "lucro": float(ksv[2])-float(ksv[4])}); st.session_state.car = st.session_state[f"car_{cx}"]; st.rerun()
                if st.button("🔓 Abrir 1 Caixa Agora", width='stretch') and ksv[3] > 0:
                    conn.execute("UPDATE kits SET qtd_cx = qtd_cx - 1 WHERE id=?", (ksv[0],))
                    for pid_p, q_p in conn.execute("SELECT id, qtd_na_cx FROM kit_pecas WHERE kit_id=?", (ksv[0],)).fetchall(): conn.execute("UPDATE kit_pecas SET stock_avulso = stock_avulso + ? WHERE id=?", (q_p, pid_p))
                    conn.commit(); st.rerun()
                if st.session_state.modo_gerente and st.button("🗑️ Eliminar Este Kit", width='stretch'):
                    conn.execute("DELETE FROM kit_pecas WHERE kit_id=?", (ksv[0],)); conn.execute("DELETE FROM kits WHERE id=?", (ksv[0],)); conn.commit(); st.rerun()
            with kv2:
                st.markdown(f"**📦 Acessórios Restantes da Caixa Aberta: {ksv[1]}**")
                pecas_cx = conn.execute("SELECT id, peca, preco_avulso, stock_avulso, COALESCE(custo_avulso,0) FROM kit_pecas WHERE kit_id=?", (ksv[0],)).fetchall()
                restantes = [x for x in pecas_cx if int(x[3]) > 0]
                if not pecas_cx: st.caption("Nenhum acessório vinculado a esta caixa.")
                elif not restantes: st.info(f"🔒 Nenhuma peça aberta de **{ksv[1]}**. Clique em **🔓 Abrir 1 Caixa Agora** ao lado.")
                else:
                    for rp_item in restantes:
                        ca1, ca2 = st.columns((2.2, 1))
                        ca1.success(f"**{rp_item[1]}** — **{rp_item[2]:,.0f} MT** | Restam: **{int(rp_item[3])} unid**")
                        if ca2.button("🛒 Carrinho", key=f"v_pc_{rp_item[0]}", width='stretch'):
                            cx = st.session_state.get("cx_sel_atual", "Caixa 1"); st.session_state.setdefault(f"car_{cx}", []).append({"tipo_item": "kit_pc", "pid": int(rp_item[0]), "nome": f"{rp_item[1]} ({ksv[1]})", "modo": "Peça", "qtd": 1, "ub": 1, "pu": float(rp_item[2]), "tot": float(rp_item[2]), "lucro": float(rp_item[2])-float(rp_item[4])}); st.session_state.car = st.session_state[f"car_{cx}"]; st.rerun()
    with t_hp:
        df_hp = pd.read_sql_query("SELECT data_hora AS Data_Hora, codigo AS Código, produto AS Produto, preco_ant AS Preço_Ant, preco_novo AS Novo_Preço FROM historico_precos ORDER BY id DESC", conn)
        if df_hp.empty: st.info("Nenhuma alteração registada ainda.")
        else: st.dataframe(df_hp, width='stretch', hide_index=True)
with aba_rec:
    st.subheader("🧾 Histórico de Recibos & Cancelamento (Exclusivo Gerente / Dono)")
    df_v = pd.read_sql_query("SELECT id AS Recibo, data_hora AS Data, cliente AS Cliente, itens AS Itens, total AS Total_MT, status AS Estado FROM vendas ORDER BY id DESC", conn)
    if df_v.empty: st.info("🧾 Ainda não há recibos emitidos nesta conta.")
    else:
        st.dataframe(df_v, width='stretch', hide_index=True)
        if not st.session_state.modo_gerente: st.warning("🔒 Apenas o **Gerente / Dono** pode cancelar recibos.")
        else:
            at = df_v[df_v["Estado"] == "Ativa"]["Recibo"].tolist()
            if at:
                rc = st.selectbox("Recibo Nº:", at)
                if st.button("🚫 CANCELAR RECIBO"): conn.execute("UPDATE vendas SET status='CANCELADO' WHERE id=?", (int(rc),)); conn.commit(); st.rerun()

with aba_cfg:
    if st.session_state.modo_gerente:
        with st.form("f_atendentes_ger"):
            st.markdown("#### 👤 Definir Nome do Atendente por Caixa (Sai no Recibo)")
            _a1 = conn.execute("SELECT nome_atendente FROM atendentes_cx WHERE caixa='Caixa 1'").fetchone()
            _a2 = conn.execute("SELECT nome_atendente FROM atendentes_cx WHERE caixa='Caixa 2'").fetchone()
            _a3 = conn.execute("SELECT nome_atendente FROM atendentes_cx WHERE caixa='Caixa 3'").fetchone()
            _ca1, _ca2, _ca3 = st.columns(3)
            _n1 = _ca1.text_input("Atendente Caixa 1:", value=_a1[0] if _a1 else "Atendente 1")
            _n2 = _ca2.text_input("Atendente Caixa 2:", value=_a2[0] if _a2 else "Atendente 2")
            _n3 = _ca3.text_input("Atendente Caixa 3:", value=_a3[0] if _a3 else "Atendente 3")
            if st.form_submit_button("💾 Guardar Nomes dos Atendentes"):
                conn.execute("INSERT OR REPLACE INTO atendentes_cx VALUES ('Caixa 1', ?)", (_n1.strip() or "Atendente 1",))
                conn.execute("INSERT OR REPLACE INTO atendentes_cx VALUES ('Caixa 2', ?)", (_n2.strip() or "Atendente 2",))
                conn.execute("INSERT OR REPLACE INTO atendentes_cx VALUES ('Caixa 3', ?)", (_n3.strip() or "Atendente 3",))
                conn.commit(); st.success("✅ Nomes dos atendentes atualizados!"); st.rerun()
    st.subheader("🎨 Personalizar Banner / Vídeo da Loja & Dados")
    os.makedirs("midia_lojas", exist_ok=True)
    if not st.session_state.modo_gerente: st.warning("🔒 Insira o **PIN Gerente/Dono** no topo para carregar vídeo/foto ou alterar dados da loja.")
    if st.session_state.modo_gerente:
        up_m = st.file_uploader("Carregar Foto/Logo ou Vídeo da Loja (MP4, JPG, PNG):", type=("png", "jpg", "jpeg", "mp4", "mov"))
        if up_m is not None:
            ext = up_m.name.split(".")[-1].lower(); tpm = "video" if ext in ("mp4", "mov") else "imagem"
            dm = os.path.join("midia_lojas", f"{re.sub(r'[^a-z0-9]','_',usr['id'])}.{ext}")
            with open(dm, "wb") as fo: fo.write(up_m.getbuffer())
            conn.execute("UPDATE cfg SET midia_path=?, midia_tipo=? WHERE id=1", (dm, tpm)); conn.commit(); st.rerun()
        with st.form("f_cf"):
            nn, nu = st.text_input("Loja:", l_nome), st.text_input("NUIT:", l_nuit)
            ne, nw, np = st.text_input("Endereço:", l_end), st.text_input("WhatsApp:", l_wa), st.text_input("PIN Gerente/Dono:", pin_dono, type="password")
            if st.form_submit_button("💾 Guardar"): conn.execute("UPDATE cfg SET nome_loja=?, nuit=?, endereco=?, whatsapp=?, pin_dono=? WHERE id=1", (nn, nu, ne, nw, np)); conn.commit(); st.rerun()

        with st.form("f_rec_cfg"):
            st.markdown("#### 🖨️ Tamanho do Recibo & Mensagem de Rodapé")
            _rca = conn.execute("SELECT rodape, tam_rec FROM cfg WHERE id=1").fetchone()
            _ntam = st.selectbox("Tamanho do Papel:", ("Talão 58mm (Mini Bluetooth)", "Talão 80mm (POS USB)", "Folha A4"), index=0 if not _rca or "58" in str(_rca[1]) else (1 if "80" in str(_rca[1]) else 2))
            _nrod = st.text_input("Mensagem de Rodapé:", value=_rca[0] if _rca and _rca[0] else "Obrigado pela preferência! Volte Sempre.")
            if st.form_submit_button("💾 Guardar Preferências do Recibo"):
                conn.execute("UPDATE cfg SET tam_rec=?, rodape=? WHERE id=1", (_ntam, _nrod)); conn.commit(); st.success("✅ Guardado!"); st.rerun()

        st.markdown("#### 💾 Cópia de Segurança (Backup & Restauro)")
        with open(DB_LOJA, "rb") as _fbkp:
            st.download_button("⬇️ Baixar Cópia de Segurança (.db)", data=_fbkp.read(), file_name=f"backup_{DB_LOJA}", mime="application/octet-stream")
        _up_bkp = st.file_uploader("Restaurar Cópia de Segurança (.db):", type=("db",))
        if _up_bkp is not None and st.button("⚠️ Restaurar Backup Agora"):
            with open(DB_LOJA, "wb") as _fout: _fout.write(_up_bkp.getbuffer())
            st.success("✅ Backup restaurado!"); st.rerun()

_, col_ex = st.columns((4, 1.2))
with col_ex:
    with st.expander("!"):
        pw_f = st.text_input("•", type="password", label_visibility="collapsed", key="pw_f_fin")
        if hashlib.sha256(pw_f.strip().lower().encode()).hexdigest() == HASH_FORN:
            st.caption(f"{usr['id']} | {acc_plano} ({acc_exp})")
            dg = st.selectbox("Dias:", (7, 30, 60, 90), index=1, key="dg_fin")
            if st.button("🔑 Gerar", key="bg_fin"): st.session_state["_ch_fin"] = f"LEO{dg}-{''.join(random.choices(string.ascii_uppercase+string.digits,k=6))}"
            if "_ch_fin" in st.session_state: st.code(st.session_state["_ch_fin"])
            if st.button("🔒 Bloquear", key="bb_fin"): auth_db.execute("UPDATE contas SET bloq=1 WHERE email_tel=?", (usr["id"],)); auth_db.commit(); st.rerun()
            if st.button("👑 Vitalício", key="bv_fin"): auth_db.execute("UPDATE contas SET plano='Vitalício Pro', expira='2099-12-31', bloq=0 WHERE email_tel=?", (usr["id"],)); auth_db.commit(); st.rerun()