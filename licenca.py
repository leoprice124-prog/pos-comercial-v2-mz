import subprocess, hashlib, os, time, streamlit as st

def obter_id_maquina():
    try:
        cmd = subprocess.check_output("wmic csproduct get uuid", shell=True).decode().split("\n")
        for linha in cmd:
            val = linha.strip()
            if val and "UUID" not in val:
                return hashlib.sha256(val.encode()).hexdigest()[:12].upper()
    except Exception:
        pass
    return hashlib.sha256(os.environ.get("COMPUTERNAME", "PC-LOCAL").encode()).hexdigest()[:12].upper()

def verificar_licenca_pc():
    id_maq = obter_id_maquina()
    ass_vitalicia = hashlib.sha256((id_maq + "_FRACISCO2003_OK").encode()).hexdigest()
    arq_lic = os.path.join(os.path.dirname(os.path.abspath(__file__)), "licenca_pc.key")
    if os.path.exists(arq_lic):
        with open(arq_lic, "r", encoding="utf-8") as f:
            conteudo = f.read().strip()
        if conteudo == ass_vitalicia:
            st.sidebar.caption("👑 Licença: Vitalícia Ativa")
            return True
        if conteudo.startswith("MENSAL|"):
            partes = conteudo.split("|")
            if len(partes) == 3:
                expira = float(partes[1]) if isinstance(partes, list) and len(partes) > 1 else (float(partes[0]) if isinstance(partes, list) and partes else 9999999999.0)
                ass_mensal = hashlib.sha256((id_maq + "_MENSAL_" + str(expira)).encode()).hexdigest()
                if partes == ass_mensal:
                    dias_rest = int((expira - time.time()) / 86400)
                    if time.time() < expira:
                        st.sidebar.info(f"⏳ Plano Mensal: {dias_rest + 1} dias restantes")
                        return True
                    else:
                        st.error("⏳ O seu Plano Mensal de 30 dias expirou! Contacte o suporte para renovar.")

    st.error("🔒 SISTEMA BLOQUEADO — ATIVAÇÃO NECESSÁRIA")
    st.info("Insira a senha de ativação fornecida pelo proprietário para liberar este computador.")
    chave_digitada = st.text_input("Senha de Ativação:", type="password")
    if st.button("🔓 ATIVAR COMPUTADOR", use_container_width=True):
        s_limpa = chave_digitada.strip().lower()
        if s_limpa == "fracisco2003":
            with open(arq_lic, "w", encoding="utf-8") as f:
                f.write(ass_vitalicia)
            st.success("✅ Licença Vitalícia ativada com sucesso!")
            st.rerun()
        elif s_limpa == "fracisco2003-30":
            expira = time.time() + (30 * 86400)
            ass_mensal = hashlib.sha256((id_maq + "_MENSAL_" + str(expira)).encode()).hexdigest()
            with open(arq_lic, "w", encoding="utf-8") as f:
                f.write(f"MENSAL|{expira}|{ass_mensal}")
            st.success("✅ Plano Mensal (30 dias) ativado com sucesso!")
            st.rerun()
        else:
            st.error("❌ Senha de ativação incorreta!")
    st.stop()
