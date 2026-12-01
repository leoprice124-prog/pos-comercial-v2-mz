from impressao_direta import imprimir_direto_windows
import sqlite3, shutil, os, urllib.parse
from datetime import datetime
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

def db_conn():
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "loja_extras.db")
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS produtos_grosso (
        codigo TEXT PRIMARY KEY, nome TEXT, preco_un REAL, preco_grosso REAL, qtd_caixa REAL, stock_un REAL, validade TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS vendas_avancadas (
        id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT, hora TEXT, tipo_venda TEXT, forma_pgto TEXT, cliente TEXT, total REAL
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS fiado (
        id INTEGER PRIMARY KEY AUTOINCREMENT, cliente TEXT, telefone TEXT, valor_divida REAL, data TEXT, status TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS despesas (
        id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT, descricao TEXT, valor REAL
    )""")
    conn.commit()
    return conn

def renderizar_modulos_avancados():
    conn = db_conn()
    df_p = pd.read_sql_query("SELECT * FROM produtos_grosso", conn)

    if st.session_state.get("recibo_html"):
        st.markdown(st.session_state["recibo_html"], unsafe_allow_html=True)
        st.session_state["ultimo_talao_txt"] = st.session_state["recibo_html"] = ""
        imprimir_direto_windows(st.session_state.get("ultimo_talao_txt", ""))

    if not df_p.empty:
        baixos = df_p[df_p["stock_un"] <= 5]
        if not baixos.empty:
            st.warning(f"⚠️ ALERTA DE STOCK BAIXO: {len(baixos)} produto(s) com 5 ou menos unidades ({', '.join(baixos['nome'].tolist())})")

    with st.sidebar.expander("💾 Cópia de Segurança (Backup)"):
        if st.button("📥 Guardar Backup Agora", use_container_width=True):
            pasta_atual = os.path.dirname(os.path.abspath(__file__))
            pasta_bkp = os.path.join(pasta_atual, "Backups_Loja")
            os.makedirs(pasta_bkp, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            for arq_db in os.listdir(pasta_atual):
                if arq_db.endswith(".db"):
                    shutil.copy2(os.path.join(pasta_atual, arq_db), os.path.join(pasta_bkp, f"{stamp}_{arq_db}"))
            st.success(f"✅ Backup guardado em Backups_Loja ({stamp})!")

    st.divider()
    st.subheader("🏪 Operações Avançadas (Retalho, Grosso, IVA, Desconto & Fiado)")
    t_retalho, t_grosso, t_cad, t_fiado, t_desp = st.tabs([
        "🛒 Venda à Unidade", "📦 Venda a Grosso", "➕ Preços Un/Grosso", "📒 Fiado / Crédito", "💸 Despesas & Lucro"
    ])

    with t_retalho:
        if df_p.empty:
            st.info("Cadastre produtos na aba '➕ Preços Un/Grosso'.")
        else:
            prod_sel = st.selectbox("Produto (Unidade):", df_p["nome"].tolist(), key="sel_un")
            row = df_p[df_p["nome"] == prod_sel].iloc[0]
            qtd_u = st.number_input("Quantidade (Unidades):", min_value=1.0, step=1.0, key="qtd_un")
            c_d1, c_d2 = st.columns(2)
            with c_d1:
                desc_u = st.number_input("Desconto (MT):", min_value=0.0, step=5.0, key="desc_un")
            with c_d2:
                iva_op_u = st.selectbox("IVA:", ["Sem IVA (0%)", "Com IVA (16%)"], key="iva_un")
            sub_u = max(0.0, (float(row["preco_un"]) * qtd_u) - desc_u)
            val_iva_u = sub_u * 0.16 if "16%" in iva_op_u else 0.0
            tot_u = sub_u + val_iva_u
            st.metric("Total Final à Unidade", f"{tot_u:,.2f} MT", delta=f"Desc: -{desc_u:,.2f} MT | IVA: +{val_iva_u:,.2f} MT")
            pgto_u = st.selectbox("Forma de Pagamento:", ["💵 Dinheiro (Cash)", "💳 Cartão de Crédito / Débito", "📱 M-Pesa / e-Mola", "📒 Fiado / Crédito"], key="pg_un")
            cli_u = st.text_input("Nome do Cliente:", key="cli_un")
            tel_u = st.text_input("Telemóvel WhatsApp:", key="tel_un")
            if pgto_u == "💵 Dinheiro (Cash)":
                recebido = st.number_input("Valor Entregue (MT):", min_value=0.0, value=tot_u, key="rec_un")
                if recebido >= tot_u:
                    st.info(f"💰 Troco: **{recebido - tot_u:,.2f} MT**")
            if st.button("✅ Finalizar e Imprimir (Unidade)", use_container_width=True, key="btn_un"):
                if qtd_u > float(row["stock_un"]):
                    st.error("❌ Stock insuficiente!")
                elif "Fiado" in pgto_u and not cli_u.strip():
                    st.error("❌ Informe o nome do cliente para venda a crédito!")
                else:
                    c = conn.cursor()
                    c.execute("UPDATE produtos_grosso SET stock_un = stock_un - ? WHERE codigo = ?", (qtd_u, row["codigo"]))
                    hoje, agora = datetime.now().strftime("%Y-%m-%d"), datetime.now().strftime("%H:%M:%S")
                    c.execute("INSERT INTO vendas_avancadas (data, hora, tipo_venda, forma_pgto, cliente, total) VALUES (?,?,?,?,?,?)",
                              (hoje, agora, "Unidade", pgto_u, cli_u or "Consumidor Final", tot_u))
                    if "Fiado" in pgto_u:
                        c.execute("INSERT INTO fiado (cliente, telefone, valor_divida, data, status) VALUES (?,?,?,?,?)",
                                  (cli_u.strip(), tel_u.strip(), tot_u, hoje, "Em Dívida"))
                    conn.commit()
                    st.session_state["ultimo_talao_txt"] = st.session_state["recibo_html"] = f"<div style='border:1px dashed #000;padding:10px;background:#fff;color:#000;'><b>TALÃO DE VENDA</b><br>Data: {hoje} {agora}<br>Cliente: {cli_u or 'Consumidor Final'}<br>Item: {prod_sel} ({qtd_u:.0f} un)<br>Desconto: {desc_u:,.2f} MT | IVA: {val_iva_u:,.2f} MT<br><b>TOTAL: {tot_u:,.2f} MT</b><br>Pagamento: {pgto_u}</div>"
                    st.rerun()

    with t_grosso:
        if df_p.empty:
            st.info("Cadastre produtos na aba '➕ Preços Un/Grosso'.")
        else:
            prod_g = st.selectbox("Produto (Caixa / Fardo):", df_p["nome"].tolist(), key="sel_gr")
            row_g = df_p[df_p["nome"] == prod_g].iloc[0]
            qtd_cx = st.number_input(f"Caixas/Fardos (1 cx = {row_g['qtd_caixa']} un):", min_value=1.0, step=1.0, key="qtd_gr")
            cg1, cg2 = st.columns(2)
            with cg1:
                desc_g = st.number_input("Desconto Grosso (MT):", min_value=0.0, step=10.0, key="desc_gr")
            with cg2:
                iva_op_g = st.selectbox("IVA (Grosso):", ["Sem IVA (0%)", "Com IVA (16%)"], key="iva_gr")
            sub_g = max(0.0, (float(row_g["preco_grosso"]) * qtd_cx) - desc_g)
            val_iva_g = sub_g * 0.16 if "16%" in iva_op_g else 0.0
            tot_g = sub_g + val_iva_g
            un_descontar = qtd_cx * float(row_g["qtd_caixa"])
            st.metric("Total Final a Grosso", f"{tot_g:,.2f} MT", delta=f"Desc: -{desc_g:,.2f} MT | IVA: +{val_iva_g:,.2f} MT")
            pgto_g = st.selectbox("Forma de Pagamento:", ["💵 Dinheiro (Cash)", "💳 Cartão de Crédito / Débito", "📱 M-Pesa / e-Mola", "📒 Fiado / Crédito"], key="pg_gr")
            cli_g = st.text_input("Cliente / Revendedor:", key="cli_gr")
            tel_g = st.text_input("Telemóvel WhatsApp:", key="tel_gr")
            if st.button("✅ Finalizar e Imprimir (Grosso)", use_container_width=True, key="btn_gr"):
                if un_descontar > float(row_g["stock_un"]):
                    st.error("❌ Stock insuficiente!")
                elif "Fiado" in pgto_g and not cli_g.strip():
                    st.error("❌ Informe o nome do cliente para venda a crédito!")
                else:
                    c = conn.cursor()
                    c.execute("UPDATE produtos_grosso SET stock_un = stock_un - ? WHERE codigo = ?", (un_descontar, row_g["codigo"]))
                    hoje, agora = datetime.now().strftime("%Y-%m-%d"), datetime.now().strftime("%H:%M:%S")
                    c.execute("INSERT INTO vendas_avancadas (data, hora, tipo_venda, forma_pgto, cliente, total) VALUES (?,?,?,?,?,?)",
                              (hoje, agora, "Grosso", pgto_g, cli_g or "Revendedor", tot_g))
                    if "Fiado" in pgto_g:
                        c.execute("INSERT INTO fiado (cliente, telefone, valor_divida, data, status) VALUES (?,?,?,?,?)",
                                  (cli_g.strip(), tel_g.strip(), tot_g, hoje, "Em Dívida"))
                    conn.commit()
                    st.session_state["ultimo_talao_txt"] = st.session_state["recibo_html"] = f"<div style='border:1px dashed #000;padding:10px;background:#fff;color:#000;'><b>TALÃO VENDA A GROSSO</b><br>Data: {hoje} {agora}<br>Cliente: {cli_g or 'Revendedor'}<br>Item: {prod_g} ({qtd_cx:.0f} cx)<br>Desconto: {desc_g:,.2f} MT | IVA: {val_iva_g:,.2f} MT<br><b>TOTAL: {tot_g:,.2f} MT</b><br>Pagamento: {pgto_g}</div>"
                    st.rerun()

    with t_cad:
        col1, col2 = st.columns(2)
        with col1:
            n_cod = st.text_input("Código do Artigo:", key="nc_cod")
            n_nom = st.text_input("Nome do Produto:", key="nc_nom")
            n_val = st.text_input("Validade (Opcional):", key="nc_val")
        with col2:
            n_pun = st.number_input("Preço à Unidade (MT):", min_value=0.0, key="nc_pun")
            n_pgr = st.number_input("Preço a Grosso / Caixa (MT):", min_value=0.0, key="nc_pgr")
            n_qcx = st.number_input("Unidades por Caixa/Fardo:", min_value=1.0, value=12.0, key="nc_qcx")
            n_stk = st.number_input("Stock Inicial (Unidades):", min_value=0.0, key="nc_stk")
        if st.button("💾 Guardar Produto (Unidade + Grosso)", use_container_width=True):
            if n_cod and n_nom:
                c = conn.cursor()
                c.execute("INSERT OR REPLACE INTO produtos_grosso VALUES (?,?,?,?,?,?,?)",
                          (n_cod.strip(), n_nom.strip(), n_pun, n_pgr, n_qcx, n_stk, n_val.strip()))
                conn.commit()
                st.success("✅ Produto guardado!")
                st.rerun()
        if not df_p.empty:
            st.table(df_p)

    with t_fiado:
        df_f = pd.read_sql_query("SELECT * FROM fiado WHERE status = 'Em Dívida' ORDER BY id DESC", conn)
        if df_f.empty:
            st.success("🎉 Nenhuma dívida pendente!")
        else:
            st.table(df_f)
            id_pagar = st.number_input("ID da Dívida para dar Baixa:", min_value=1, step=1)
            if st.button("💰 Marcar Dívida como Paga", use_container_width=True):
                c = conn.cursor()
                c.execute("UPDATE fiado SET status = 'Pago' WHERE id = ?", (id_pagar,))
                conn.commit()
                st.success("✅ Pagamento registado!")
                st.rerun()
            for _, r_f in df_f.iterrows():
                if r_f["telefone"]:
                    num = "".join(filter(str.isdigit, str(r_f["telefone"])))
                    if len(num) == 9: num = "258" + num
                    msg = urllib.parse.quote(f"Olá {r_f['cliente']}, lembramos que tem um saldo pendente de {r_f['valor_divida']:,.2f} MT na nossa loja.")
                    st.markdown(f"📲 [Cobrar {r_f['cliente']} ({r_f['valor_divida']:,.2f} MT) no WhatsApp](https://wa.me{num}?text={msg})")

    with t_desp:
        d_desc = st.text_input("Descrição da Despesa:")
        d_val = st.number_input("Valor da Despesa (MT):", min_value=0.0)
        if st.button("💸 Registar Despesa", use_container_width=True) and d_desc and d_val > 0:
            c = conn.cursor()
            c.execute("INSERT INTO despesas (data, descricao, valor) VALUES (?,?,?)",
                      (datetime.now().strftime("%Y-%m-%d"), d_desc.strip(), d_val))
            conn.commit()
            st.success("✅ Despesa registada!")
            st.rerun()
        df_va = pd.read_sql_query("SELECT * FROM vendas_avancadas ORDER BY id DESC", conn)
        df_dp = pd.read_sql_query("SELECT * FROM despesas ORDER BY id DESC", conn)
        tot_vendas_adv = float(df_va["total"].sum()) if not df_va.empty else 0.0
        tot_desp = float(df_dp["valor"].sum()) if not df_dp.empty else 0.0
        c1, c2, c3 = st.columns(3)
        c1.metric("Vendas (Un + Grosso)", f"{tot_vendas_adv:,.2f} MT")
        c2.metric("Total Despesas", f"{tot_desp:,.2f} MT")
        c3.metric("Lucro Líquido Real", f"{tot_vendas_adv - tot_desp:,.2f} MT")
        if not df_va.empty:
            st.table(df_va)