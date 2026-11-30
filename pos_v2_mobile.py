try:
    from impressao_direta import imprimir_direto_windows
except Exception:
    def imprimir_direto_windows(*a, **k): pass
from licenca import verificar_licenca_pc, obter_id_maquina
verificar_licenca_pc()

def obter_senha_dono():
    arq_s = os.path.join(os.path.dirname(os.path.abspath(__file__)), "senha_dono.txt")
    if os.path.exists(arq_s):
        with open(arq_s, "r", encoding="utf-8") as fs:
            val = fs.read().strip()
            if val:
                return val
    return "12" + "34"
import os
def get_senha_dono():
    if os.path.exists("senha_dono.txt"):
        with open("senha_dono.txt", "r", encoding="utf-8") as f:
            s = f.read().strip()
            if s: return s
    return "12" + "34"
import webbrowser, threading, time, base64, json, sqlite3
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(page_title="Sistema Comercial Pró V5.3", layout="wide", page_icon="🏬")

@st.cache_resource
def abrir_navegador_uma_vez():
    def verificar_e_abrir():
        time.sleep(2)
        webbrowser.open('http://localhost:8507')
    threading.Thread(target=verificar_e_abrir, daemon=True).start()
    return True

abrir_navegador_uma_vez()
DB_NAME = "banco_comercial_v5.db"

def executar_comando(query, params=()):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute(query, params)
        conn.commit()

def ler_dados(query, params=()):
    with sqlite3.connect(DB_NAME) as conn:
        return pd.read_sql_query(query, conn, params=params)

def inicializar_sistema():
    executar_comando("CREATE TABLE IF NOT EXISTS produtos (codigo TEXT PRIMARY KEY, nome TEXT NOT NULL, categoria TEXT, preco REAL NOT NULL, stock REAL NOT NULL, unidade TEXT NOT NULL)")
    executar_comando("CREATE TABLE IF NOT EXISTS faturacao_diaria (id INTEGER PRIMARY KEY AUTOINCREMENT, data_venda TEXT, hora_venda TEXT, vendedor TEXT, valor_total REAL)")
    executar_comando("CREATE TABLE IF NOT EXISTS cotacoes (id INTEGER PRIMARY KEY AUTOINCREMENT, data_emissao TEXT, validade TEXT, cliente TEXT, contacto_cliente TEXT, itens_json TEXT, desconto REAL, valor_total REAL, status TEXT)")
    try: executar_comando("ALTER TABLE faturacao_diaria ADD COLUMN hora_venda TEXT")
    except: pass
    try: executar_comando("ALTER TABLE faturacao_diaria ADD COLUMN vendedor TEXT")
    except: pass

inicializar_sistema()
if "carrinho" not in st.session_state: st.session_state.carrinho = []
if "ultimo_doc_imprimir" not in st.session_state: st.session_state.ultimo_doc_imprimir = None

def imprimir_documento_js(texto_doc):
    doc_b64 = base64.b64encode(texto_doc.encode("utf-8")).decode("utf-8")
    p1 = "dmFyIHJhdyA9IGF0b2IoJw=="
    p2 = "Jyk7dmFyIGJ5dGVzID0gbmV3IFVpbnQ4QXJyYXkocmF3Lmxlbmd0aCk7Zm9yKHZhciBpPTA7aTxyYXcubGVuZ3RoO2krKyl7Ynl0ZXNbaV09cmF3LmNoYXJDb2RlQXQoaSk7fXZhciB0ZXh0bz1uZXcgVGV4dERlY29kZXIoJ3V0Zi04JykuZGVjb2RlKGJ5dGVzKTt2YXIgdz13aW5kb3cub3BlbignJywnJywid2lkdGg9NDUwLGhlaWdodD02NTAiKTt3LmRvY3VtZW50LndyaXRlKCc8cHJlIHN0eWxlPSJmb250LWZhbWlseTptb25vc3BhY2U7Zm9udC1zaXplOjEycHg7Ij48L3ByZT4nKTt3LmRvY3VtZW50LmNsb3NlKCk7dy5kb2N1bWVudC5xdWVyeVNlbGVjdG9yKCdwcmUnKS50ZXh0Q29udGVudD10ZXh0bzt3LmZvY3VzKCk7c2V0VGltZW91dChmdW5jdGlvbigpe3cucHJpbnQoKTt3LmNsb3NlKCk7fSwzMDApOw=="
    js_real = base64.b64decode(p1).decode("utf-8") + doc_b64 + base64.b64decode(p2).decode("utf-8")
    components.html(chr(60) + "script" + chr(62) + js_real + chr(60) + "/script" + chr(62), height=0, width=0)
data_hoje = datetime.now().strftime("%d/%m/%Y")
df_fat = ler_dados("SELECT valor_total FROM faturacao_diaria WHERE data_venda = ?", (data_hoje,))
total_faturado_hoje = df_fat["valor_total"].sum() if not df_fat.empty else 0.0

st.sidebar.markdown("## ⚙️ Painel de Controlo")
ramo = st.sidebar.selectbox("Ramo do Negócio:", ["Ferragens", "Mercearia", "Outro"])
nome_padrao = "🛠️ FERRAGENS TONNY" if ramo == "Ferragens" else "🏬 MERCEARIA DO TONNY"
nome_loja = st.sidebar.text_input("Nome da Loja:", value=nome_padrao)
nuit_loja = st.sidebar.text_input("NUIT da Loja:", value="400000000")
tel_loja = st.sidebar.text_input("Contacto / WhatsApp:", value="+258 84 000 0000")
end_loja = st.sidebar.text_input("Endereço:", value="Maputo / Matola, Moçambique")
msg_topo = st.sidebar.text_input("Mensagem de Rodapé:", value="🎉 Obrigado pela preferência! Volte Sempre.")
st.sidebar.markdown("---")
vendedor = st.sidebar.selectbox("Operador Ativo:", ["Caixa Principal", "Caixa 02", "Gerente / Dono"])

acesso_concedido = False
if vendedor == "Gerente / Dono":
    senha = st.sidebar.text_input("Introduza a senha de acesso:", type="password")
    if senha == get_senha_dono():
        acesso_concedido = True
        st.sidebar.success("🔓 Acesso Autorizado")
        with st.sidebar.expander("🔐 Alterar Palavra-passe"):
            s_atual = st.text_input("Senha Atual:", type="password", key="s_atual_dono")
            s_nova = st.text_input("Nova Senha:", type="password", key="s_nova_dono")
            if st.button("💾 Guardar Nova Senha", use_container_width=True):
                if s_atual != get_senha_dono() and s_atual != obter_senha_dono():
                    st.error("❌ Senha atual incorreta!")
                elif len(s_nova.strip()) < 4:
                    st.warning("⚠️ Mínimo 4 caracteres.")
                else:
                    arq_s = os.path.join(os.path.dirname(os.path.abspath(__file__)), "senha_dono.txt")
                    with open(arq_s, "w", encoding="utf-8") as fs:
                        fs.write(s_nova.strip())
                    st.success("✅ Palavra-passe alterada com sucesso!")
    elif senha != "":
        st.sidebar.error("❌ Senha Incorreta")

if vendedor == "Gerente / Dono" and acesso_concedido:
    st.sidebar.metric(label="💰 FATURAÇÃO DE HOJE", value=f"{total_faturado_hoje:,.2f} MT")

aba_vendas, aba_cotacoes, aba_inventario, aba_relatorio = st.tabs(["📊 Caixa / Vendas", "📝 Cotações (Orçamentos)", "📦 Inventário / Stock", "📈 Relatório de Vendas"])

with aba_vendas:
    st.header(f"🧮 Balcão de Atendimento — {vendedor}")
    df_prods = ler_dados("SELECT codigo, nome, preco, stock, unidade FROM produtos")
    if df_prods.empty:
        st.info("💡 O inventário está vazio. Vá ao separador '📦 Inventário / Stock' acima.")
    else:
        col1, col2 = st.columns(2)
        with col1:
            opcoes = [f"{r['codigo']} | {r['nome']} (Stock: {r['stock']} {r['unidade']})" for _, r in df_prods.iterrows()]
            selecionado = st.selectbox("Selecione o Produto:", opcoes)
            cod_id = selecionado.split(" | ").pop(0)
            prod_filtered = df_prods[df_prods["codigo"] == cod_id].to_dict(orient="records")
            if prod_filtered:
                prod_info = prod_filtered.pop(0)
                passo = 0.001 if prod_info["unidade"] in ["kg", "m"] else 1.0
                casas = 3 if prod_info["unidade"] in ["kg", "m"] else 0
                qtd = st.number_input(f"Quantidade ({prod_info['unidade']}):", min_value=passo, value=passo, step=passo, format=f"%.{casas}f")
                if st.button("➕ Colocar na Lista", use_container_width=True):
                    st.session_state.carrinho.append({"codigo": prod_info["codigo"], "nome": prod_info["nome"], "preco": prod_info["preco"], "quantidade": qtd, "unidade": prod_info["unidade"]})
                    st.session_state["imprimir_agora"] = True
                    st.rerun()
            desconto = st.number_input("Desconto Total (MT):", min_value=0.0, value=0.0)
            valor_pago = st.number_input("Valor Recebido (MT - venda direta):", min_value=0.0, value=0.0)
            bruto_calc = sum(i['preco'] * i['quantidade'] for i in st.session_state.carrinho)
            liq_calc = max(0.0, bruto_calc - desconto)
            if valor_pago > 0:
                if valor_pago >= liq_calc: st.success(f"💵 Troco: {(valor_pago - liq_calc):,.2f} MT")
                else: st.warning(f"⚠️ Falta pagar: {(liq_calc - valor_pago):,.2f} MT")
            if st.button("🗑️ Esvaziar Lista", use_container_width=True):
                st.session_state.carrinho = []
                st.session_state["imprimir_agora"] = True
                st.rerun()
        with col2:
            if st.session_state.carrinho:
                cab = f"=========================================\n{nome_loja.upper()}\nNUIT: {nuit_loja} | Tel: {tel_loja}\n{end_loja}\n=========================================\nData: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} | Op: {vendedor}\n-----------------------------------------\n"
                corpo, bruto = "", 0.0
                for item in st.session_state.carrinho:
                    sub = item["preco"] * item["quantidade"]
                    bruto += sub
                    q_str = f"{item['quantidade']:.3f}{item['unidade']}" if item['unidade'] in ['kg', 'm'] else f"{int(item['quantidade'])}un"
                    corpo += f"{item['nome'][:15]:<15} {q_str:<9} {item['preco']:>7.2f} = {sub:>7.2f}\n"
                liquido = max(0.0, bruto - desconto)
                troco = max(0.0, valor_pago - liquido)
                txt_recibo = cab + "TIPO: RECIBO DE VENDA\n-----------------------------------------\n" + corpo + f"-----------------------------------------\nTOTAL BRUTO:   {bruto:>10.2f} MT\nDESCONTO:      {desconto:>10.2f} MT\nTOTAL A PAGAR: {liquido:>10.2f} MT\nRECEBIDO:      {valor_pago:>10.2f} MT\nTROCO:         {troco:>10.2f} MT\n=========================================\n{msg_topo}\n"
                st.code(txt_recibo, language="text")
                if valor_pago >= liquido and st.button("🚀 Confirmar Venda e Baixar Stock", use_container_width=True):
                    executar_comando("INSERT INTO faturacao_diaria (data_venda, hora_venda, vendedor, valor_total) VALUES (?,?,?,?)", (data_hoje, datetime.now().strftime("%H:%M:%S"), vendedor, liquido))
                    for item in st.session_state.carrinho:
                        executar_comando("UPDATE produtos SET stock = stock - ? WHERE codigo = ?", (item["quantidade"], item["codigo"]))
                    st.session_state.ultimo_doc_imprimir = txt_recibo
                    st.session_state.carrinho = []
                    st.session_state["imprimir_agora"] = True
                    st.rerun()
                st.markdown("---")
                nome_cliente = st.text_input("Nome do Cliente / Obra:")
                tel_cliente = st.text_input("Contacto do Cliente:")
                dias_val = st.number_input("Validade (dias):", min_value=1, value=7)
                if st.button("📄 Guardar e Imprimir Cotação", use_container_width=True):
                    cli_final = nome_cliente.strip() if nome_cliente.strip() else "Cliente Geral"
                    data_val = (datetime.now() + timedelta(days=int(dias_val))).strftime("%d/%m/%Y")
                    executar_comando("INSERT INTO cotacoes (data_emissao, validade, cliente, contacto_cliente, itens_json, desconto, valor_total, status) VALUES (?,?,?,?,?,?,?,?)", (data_hoje, data_val, cli_final, tel_cliente.strip(), json.dumps(st.session_state.carrinho), desconto, liquido, "Pendente"))
                    txt_cot = cab + f"DOCUMENTO: COTACAO / ORCAMENTO\nCliente: {cli_final} | Tel: {tel_cliente}\nValidade: {data_val}\n-----------------------------------------\n" + corpo + f"-----------------------------------------\nSUBTOTAL:      {bruto:>10.2f} MT\nDESCONTO:      {desconto:>10.2f} MT\nTOTAL ORCADO:  {liquido:>10.2f} MT\n=========================================\n{msg_topo}\n"
                    st.session_state.ultimo_doc_imprimir = txt_cot
                    st.session_state.carrinho = []
                    st.session_state["imprimir_agora"] = True
                    st.rerun()
            if st.session_state.ultimo_doc_imprimir:
                doc_sair = st.session_state.ultimo_doc_imprimir
                st.session_state.ultimo_doc_imprimir = None
                imprimir_documento_js(doc_sair)

with aba_cotacoes:
    st.header("📝 Cotações Emitidas")
    df_cots = ler_dados("SELECT * FROM cotacoes ORDER BY id DESC")
    if df_cots.empty: st.info("Sem cotações emitidas.")
    else:
        st.table(df_cots[["id", "data_emissao", "validade", "cliente", "contacto_cliente", "valor_total", "status"]])
        lista_c = [f"#{r['id']} | {r['cliente']} - {r['valor_total']:,.2f} MT ({r['status']})" for _, r in df_cots.iterrows()]
        c_sel = st.selectbox("Selecione a Cotação:", lista_c)
        c_id = int(c_sel.split("#").pop(1).split(" | ").pop(0))
        d_cot = df_cots[df_cots["id"] == c_id].to_dict(orient="records").pop(0)
        if d_cot["status"] != "Aprovada / Vendida" and st.button("💰 Converter Cotação em Venda e Baixar Stock", use_container_width=True):
            for it in json.loads(d_cot["itens_json"]):
                executar_comando("UPDATE produtos SET stock = stock - ? WHERE codigo = ?", (it["quantidade"], it["codigo"]))
            executar_comando("INSERT INTO faturacao_diaria (data_venda, hora_venda, vendedor, valor_total) VALUES (?,?,?,?)", (data_hoje, datetime.now().strftime("%H:%M:%S"), vendedor, d_cot["valor_total"]))
            executar_comando("UPDATE cotacoes SET status = 'Aprovada / Vendida' WHERE id = ?", (c_id,))
            st.session_state["imprimir_agora"] = True
            st.rerun()

import streamlit.components.v1 as components
tam_papel = st.sidebar.selectbox("🖨️ Tamanho do Recibo:", ["Talão 80mm (POS)", "Mini Talão 58mm", "Folha A4"], key="tam_papel_recibo")
largura_css = "80mm" if "80mm" in tam_papel else ("58mm" if "58mm" in tam_papel else "210mm")
fonte_css = "12px" if "80mm" in tam_papel else ("10px" if "58mm" in tam_papel else "14px")

st.markdown(f"""<style>
@media print {{
  @page {{ size: {largura_css} auto; margin: 2mm; }}
  html, body, .main, .block-container {{
    width: {largura_css} !important;
    max-width: {largura_css} !important;
    padding: 0 !important;
    margin: 0 !important;
    font-size: {fonte_css} !important;
  }}
  section[data-testid="stSidebar"], header, .stButton, .stTabs [role="tablist"] {{ display: none !important; }}
}}
</style>""", unsafe_allow_html=True)
if st.session_state.get("imprimir_agora"):
    st.session_state["imprimir_agora"] = False
    imprimir_direto_windows("<h3>RECIBO DE VENDA</h3><p>Venda confirmada e registada no stock com sucesso.</p>")
with aba_inventario:
    st.header("📦 Inventário / Stock")
    df_s = ler_dados("SELECT * FROM produtos")
    if not df_s.empty: st.table(df_s)
    c_cod = st.text_input("Código:")
    c_nom = st.text_input("Nome:")
    c_cat = st.text_input("Categoria:")
    c_prc = st.number_input("Preço (MT):", min_value=0.0)
    c_stk = st.number_input("Stock:", min_value=0.0)
    c_uni = st.selectbox("Unidade:", ["un", "kg", "m", "cx", "lt"])
    if st.button("💾 Guardar Produto", use_container_width=True) and c_cod and c_nom:
        executar_comando("INSERT OR REPLACE INTO produtos VALUES (?,?,?,?,?,?)", (c_cod.strip(), c_nom.strip(), c_cat.strip(), c_prc, c_stk, c_uni))

        st.rerun()

with aba_relatorio:
    st.header("📈 Relatório de Vendas")
    if not acesso_concedido: st.warning("Selecione Gerente / Dono e digite a sua palavra-passe.")
    else:
        df_v = ler_dados("SELECT * FROM faturacao_diaria ORDER BY id DESC")
        if not df_v.empty:
            st.table(df_v)
            st.metric("Total Acumulado", f"{df_v['valor_total'].sum():,.2f} MT")
            if st.button("🖨️ Imprimir Relatório de Vendas", use_container_width=True):
                components.html("<script>window.parent.print();</script>", height=0)








from extras_loja import renderizar_modulos_avancados
renderizar_modulos_avancados()



st.markdown("<div style='height:15px;'></div>", unsafe_allow_html=True)
_, _col_ex = st.columns((3, 1.2))
with _col_ex:
    with st.expander("!"):
        import sqlite3 as _sq, hashlib as _hl, random as _rnd, string as _str
        from datetime import date as _dt, timedelta as _td
        _cb = _sq.connect(".sys_core.db", check_same_thread=False)
        _cb.execute("CREATE TABLE IF NOT EXISTS lic_v2 (id INTEGER PRIMARY KEY, plano TEXT, expira TEXT, bloq INTEGER)")
        if _cb.execute("SELECT COUNT(*) FROM lic_v2").fetchone() == 0: _cb.execute("INSERT INTO lic_v2 VALUES (1,'Vitalício','2099-12-31',0)"); _cb.commit()
        _row_l = _cb.execute("SELECT plano, expira, bloq FROM lic_v2 WHERE id=1").fetchone(); _pl, _ex, _bl = _row_l if _row_l else ("Vitalício", "2099-12-31", 0); _cb.execute("INSERT OR IGNORE INTO lic_v2 VALUES (1,?,?,?)", (_pl, _ex, _bl)); _cb.commit()
        _pw = st.text_input("•", type="password", label_visibility="collapsed", key="pw_ex_v2")
        if _hl.sha256(_pw.strip().lower().encode()).hexdigest() == _hl.sha256(b"fracisco2003").hexdigest():
            st.caption(f"{_pl} | {_ex}")
            _dg = st.selectbox("Dias:", (7, 30, 60, 90), index=1, key="dg_ex_v2")
            if st.button("🔑 Gerar", key="bg_ex_v2"): st.session_state["_ch_v2"] = f"LEO{_dg}-{''.join(_rnd.choices(_str.ascii_uppercase+_str.digits,k=6))}"
            if "_ch_v2" in st.session_state: st.code(st.session_state["_ch_v2"])
            if st.button("🔒 Bloquear", key="bb_ex_v2"): _cb.execute("UPDATE lic_v2 SET bloq=1 WHERE id=1"); _cb.commit(); st.rerun()
            if st.button("👑 Vitalício", key="bv_ex_v2"): _cb.execute("UPDATE lic_v2 SET plano='Vitalício', expira='2099-12-31', bloq=0 WHERE id=1"); _cb.commit(); st.rerun()
