import os
import urllib.parse
import requests
import streamlit as st
from PIL import Image
import requests

url_torre = "http://127.0.0.1:5000/api/pedido"  # ou a URL pública da Torre
headers = {"Content-Type": "application/json"}
token_torre = st.secrets.get("TORRE_TOKEN", "")
if token_torre:
    headers["X-Torre-Token"] = token_torre

payload = {
    "modalidade": modalidade,          # "Moto" ou "Fiorino"
    "cliente_nome": cliente_nome,
    "cliente_whatsapp": cliente_whatsapp,
    "distancia_km": float(distancia),
    "origem": origem,
    "destino": destino,
    "observacao": observacao,
    "valor_bruto": float(valor_final), # opcional: se omitir, a Torre calcula
}

resp = requests.post(url_torre, json=payload, headers=headers, timeout=10)
print(resp.status_code, resp.text)

# --- 1. CARREGAMENTO DOS SEGREDOS (BLINDAGEM) ---
try:
    BASE_MOTO = float(st.secrets["BASE_MOTO"])
    BASE_LONGA_MOTO = float(st.secrets["BASE_LONGA_MOTO"])
    KM_MOTO = float(st.secrets["KM_MOTO"])
    BASE_FIORINO = float(st.secrets["BASE_FIORINO"])
    KM_FIORINO = float(st.secrets["KM_FIORINO"])
    LINK_RASTREIO = st.secrets["LINK_RASTREIO"]
    TOKEN = st.secrets["TELEGRAM_TOKEN"]
    CHAT_ID = st.secrets["CHAT_ID"]
except Exception:
    st.error("⚠️ Erro de Configuração Crítico: Segredos não encontrados no painel do Streamlit.")
    st.stop()

TORRE_API_URL = str(st.secrets.get("TORRE_API_URL", "")).strip().rstrip("/")
TORRE_TOKEN = str(st.secrets.get("TORRE_TOKEN", "")).strip()

st.set_page_config(page_title="RWVLOG - Portal de Logística", layout="centered", page_icon="📦")

# --- 2. ESTILO BLACK & GOLD (IDENTIDADE RWV) ---
st.markdown("""
    <style>
    .main { background-color: #0e1117; color: white; }
    h3 { color: #d4af37; text-align: center; font-weight: bold; margin-top: 0px;}
    div[data-testid="stBlock"] { border: 1px solid #333; padding: 20px; border-radius: 10px; background-color: #161a24; }
    .stButton>button { width: 100%; border-radius: 5px; height: 3.5em; font-weight: bold; background-color: #d4af37; color: black; border: none; transition: all 0.3s; }
    .stButton>button:hover { background-color: #b8860b; color: white; transform: scale(1.02); }
    input { background-color: #0e1117 !important; color: white !important; border: 1px solid #444 !important; }
    </style>
    """, unsafe_allow_html=True)

# Banner / Logo
try:
    if os.path.exists("assets/rwv_logo.png"):
        st.image(Image.open("assets/rwv_logo.png"), use_container_width=True)
    else:
        st.markdown("### 📦 RWVLOG - LOGÍSTICA")
except Exception:
    st.markdown("### 📦 RWVLOG - LOGÍSTICA")

st.markdown("### 🏢 Sistema de Despacho Inteligente")

# --- 3. FORMULÁRIO OPERACIONAL ---
with st.container():
    col1, col2 = st.columns(2)
    with col1:
        nome = st.text_input("👤 Nome do Solicitante", placeholder="Ex: João Silva")
        whatsapp = st.text_input("📱 WhatsApp", placeholder="DDD + Número (ex: 11999998888)")
    with col2:
        origem = st.text_input("📍 Ponto de Coleta", placeholder="Endereço completo")
        destino = st.text_input("🏁 Ponto de Entrega", placeholder="Endereço completo")

    col3, col4 = st.columns([2, 1])
    with col3:
        modalidade = st.selectbox("🚚 Modalidade", ["Moto 🏍️", "Fiorino 🚚"])
    with col4:
        distancia = st.number_input("🛣️ KM Estimado", min_value=0.0, step=0.1, help="Distância total da rota")

    observacao = st.text_area("💬 Observações Importantes", placeholder="Referências, nome de quem recebe, etc.")

# --- 4. LÓGICA DE CÁLCULO ---
if modalidade == "Moto 🏍️":
    bandeirada = BASE_LONGA_MOTO if distancia > 10 else BASE_MOTO
    total = bandeirada + (distancia * KM_MOTO)
    valor_final = round(max(7.50, total), 2)
else:
    total = BASE_FIORINO + (distancia * KM_FIORINO)
    valor_final = round(max(35.00, total), 2)

valor_formatado = f"R$ {valor_final:,.2f}".replace(",", "v").replace(".", ",").replace("v", ".")

if st.button("📊 SIMULAR VALOR DO FRETE"):
    st.info(f"💰 O valor estimado para esta rota é: *{valor_formatado}*")

st.markdown("---")


def despachar_para_torre(payload_pedido: dict) -> tuple[bool, str]:
    if not TORRE_API_URL:
        return False, "TORRE_API_URL não configurada nos secrets."
    headers = {"Content-Type": "application/json"}
    if TORRE_TOKEN:
        headers["X-Torre-Token"] = TORRE_TOKEN
    try:
        resp = requests.post(
            f"{TORRE_API_URL}/api/pedido",
            json=payload_pedido,
            headers=headers,
            timeout=6,
        )
        if resp.status_code in (200, 201):
            return True, "Enviado à Torre de Controle e parceiros."
        return False, f"Torre respondeu HTTP {resp.status_code}."
    except Exception as exc:
        return False, f"Falha ao alcançar a Torre: {exc}"


# --- 5. DISPARO CENTRALIZADO (TELEGRAM + TORRE DE CONTROLE) ---
if st.button("🚀 CONFIRMAR E SOLICITAR AGORA"):
    nome_limpo = nome.strip()
    whats_limpo = "".join(ch for ch in whatsapp if ch.isdigit())
    origem_limpa = origem.strip()
    destino_limpo = destino.strip()
    obs_limpa = observacao.strip()

    if nome_limpo and len(whats_limpo) >= 10 and origem_limpa and destino_limpo and distancia > 0:
        msg_cliente = (
            f"📦 RWVLOG - CONFIRMAÇÃO DE PEDIDO\n\n"
            f"Olá, {nome_limpo}! Sua solicitação foi recebida.\n"
            f"💰 Valor: {valor_formatado}\n\n"
            f"Para acompanhar o deslocamento e ter suporte em tempo real, entre no nosso grupo oficial:\n"
            f"🔗 {LINK_RASTREIO}\n\n"
            f"Obrigado por confiar na RWVLOG!"
        )

        texto_url = urllib.parse.quote(msg_cliente)
        link_direto_whatsapp = f"https://wa.me/55{whats_limpo}?text={texto_url}"

        payload_torre = {
            "origem": origem_limpa,
            "destino": destino_limpo,
            "distancia_km": float(distancia),
            "valor_bruto": valor_final,
            "modalidade": modalidade,
            "cliente_nome": nome_limpo,
            "observacao": obs_limpa,
        }
        torre_ok, torre_msg = despachar_para_torre(payload_torre)

        status_torre_txt = "✅ Despachado para o App/Torre" if torre_ok else f"⚠️ Torre: {torre_msg}"
        texto_telegram = (
            f"🔔 *NOVO PEDIDO DE FRETE*\n"
            f"---------------------------\n"
            f"🛠️ *Modal:* {modalidade}\n"
            f"👤 *Cliente:* {nome_limpo}\n"
            f"📱 *WhatsApp:* {whats_limpo}\n"
            f"📍 *Coleta:* {origem_limpa}\n"
            f"🏁 *Entrega:* {destino_limpo}\n"
            f"🛣️ *Distância:* {distancia} KM\n"
            f"💰 *VALOR:* {valor_formatado}\n"
            f"💬 *Obs:* {obs_limpa or '-'}\n"
            f"📡 *Status:* {status_torre_txt}\n"
            f"---------------------------\n"
            f"✅ [Abrir WhatsApp do Cliente]({link_direto_whatsapp})"
        )

        try:
            tg_resp = requests.post(
                f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                json={"chat_id": CHAT_ID, "text": texto_telegram, "parse_mode": "Markdown"},
                timeout=6,
            )
            tg_ok = tg_resp.ok
        except Exception as e:
            tg_ok = False
            st.error(f"Erro ao notificar no Telegram: {e}")

        if tg_ok or torre_ok:
            st.success("✅ Solicitação registrada com sucesso!")
            if torre_ok:
                st.info("📡 Pedido enviado para a Torre de Controle e disparado para os parceiros conectados no app.")
            else:
                st.warning(f"⚠️ {torre_msg} (Aviso enviado no Telegram para despacho manual).")

            st.link_button("📲 CLIQUE AQUI PARA ENVIAR MENSAGEM AO CLIENTE", link_direto_whatsapp)
            st.markdown("### 📱 Mensagem para o cliente:")
            st.code(msg_cliente)
            st.balloons()
        else:
            st.error("❌ Não foi possível enviar a solicitação nem ao Telegram nem à Torre.")
    else:
        st.error("⚠️ Por favor, preencha todos os campos obrigatórios (Nome, WhatsApp válido com DDD, Origem, Destino e Distância maior que 0).")
