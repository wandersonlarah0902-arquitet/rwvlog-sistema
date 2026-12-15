import os
import requests
import streamlit as st

st.set_page_config(page_title="RWVLOG • Área do Cliente", page_icon="📦", layout="centered")


def ler_config(chave: str, padrao: str = "") -> str:
    try:
        if chave in st.secrets:
            valor = st.secrets[chave]
            if valor is not None and str(valor).strip() != "":
                return str(valor).strip()
    except Exception:
        pass
    env_val = os.environ.get(chave, "")
    return env_val.strip() if env_val else padrao


def calcular_frete(distancia_km: float, modalidade: str) -> float:
    km = max(0.0, float(distancia_km or 0.0))
    mod = (modalidade or "Moto").strip().lower()

    if mod == "fiorino":
        total = 35.00 + (km * 3.00)
        return round(max(35.00, total), 2)

    total = 7.50 + (km * 1.50)
    return round(max(7.50, total), 2)


def formatar_moeda_br(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


url_torre_base = ler_config("http://127.0.0.1:5000/painel", "").rstrip("/")
token_torre = ler_config("TORRE_TOKEN", "")

st.title("📦 RWVLOG • Solicitação de Entrega")
st.caption("Calcule o frete e envie o pedido para a Torre de Controle.")

with st.form("form_pedido_rwvlog"):
    modalidade = st.selectbox("Modalidade", ["Moto", "Fiorino"], index=0)
    distancia = st.number_input("KM Estimado", min_value=0.0, max_value=1000.0, value=8.0, step=0.5)

    col1, col2 = st.columns(2)
    with col1:
        cliente_nome = st.text_input("Nome do cliente", placeholder="Ex: Joana")
    with col2:
        cliente_whatsapp = st.text_input("WhatsApp (DDD + número)", placeholder="Ex: 41999998888")

    origem = st.text_input("Origem (Retirada)", value="Rua Mateus Leme, 1200")
    destino = st.text_input("Destino (Entrega)", value="Rua Vicente Machado, 450")
    observacao = st.text_area("Observações importantes", placeholder="Ex: Apartamento 302, falar com porteiro...")

    simular = st.form_submit_button("💰 Simular Valor do Frete")
    enviar = st.form_submit_button("🚀 Confirmar e Enviar Pedido")

valor_estimado = calcular_frete(distancia, modalidade)

if simular or not enviar:
    st.info(f"Valor estimado para **{modalidade}** ({distancia:.1f} km): **{formatar_moeda_br(valor_estimado)}**")

if enviar:
    if not cliente_nome.strip():
        st.warning("Informe o nome do cliente antes de enviar.")
    elif not origem.strip() or not destino.strip():
        st.warning("Preencha a origem e o destino.")
    elif not url_torre_base:
        st.error("A URL da Torre (`URL_TORRE`) ainda não está configurada nos Secrets ou variáveis de ambiente.")
    else:
        endpoint = f"{url_torre_base}/api/pedido"
        headers = {"Content-Type": "application/json"}
        if token_torre:
            headers["X-Torre-Token"] = token_torre

        payload = {
            "modalidade": modalidade,
            "cliente_nome": cliente_nome.strip(),
            "cliente_whatsapp": cliente_whatsapp.strip(),
            "distancia_km": float(distancia),
            "origem": origem.strip(),
            "destino": destino.strip(),
            "observacao": observacao.strip(),
            "valor_bruto": valor_estimado,
        }

        try:
            resp = requests.post(endpoint, json=payload, headers=headers, timeout=12)
            if resp.status_code in (200, 201):
                dados = resp.json() if resp.content else {}
                pedido_criado = dados.get("pedido", {})
                codigo = pedido_criado.get("codigo", "Gerado")
                st.success(f"Pedido **{codigo}** enviado com sucesso! Valor: **{formatar_moeda_br(valor_estimado)}**.")
            elif resp.status_code == 401:
                st.error("Acesso negado pela Torre (401). Verifique o `TORRE_TOKEN`.")
            else:
                st.error(f"A Torre respondeu com status {resp.status_code}: {resp.text}")
        except requests.RequestException as exc:
            st.error(f"Não foi possível conectar à Torre em `{endpoint}`: {exc}")
