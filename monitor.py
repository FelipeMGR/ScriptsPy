import streamlit as st
import psutil
import time
import pandas as pd
from prometheus_client import start_http_server, Gauge, Counter

# --- CONFIGURAÇÃO DO PROMETHEUS ---
# Usamos @st.cache_resource para garantir que o servidor inicie apenas UMA vez
@st.cache_resource
def iniciar_prometheus():
    # Inicia o servidor na porta 8000
    start_http_server(8000)
    return True

# Definição das Métricas (Gauges para valores que sobem e descem)
CPU_GAUGE = Gauge('sistema_cpu_percent', 'Uso de CPU em porcentagem')
MEM_GAUGE = Gauge('sistema_memoria_percent', 'Uso de Memoria em porcentagem')
# Counters para valores que sempre crescem (bytes de rede)
NET_SENT_COUNTER = Counter('sistema_rede_enviados_bytes', 'Total de bytes enviados')
NET_RECV_COUNTER = Counter('sistema_rede_recebidos_bytes', 'Total de bytes recebidos')

# Inicia o servidor (se ainda não estiver rodando)
iniciar_prometheus()

# --- FIM DA CONFIGURAÇÃO PROMETHEUS ---

st.set_page_config(page_title="Monitor + Prometheus", layout="wide")
st.title("📊 Monitor Expondo para Prometheus")

# Variáveis de estado para calcular velocidade da rede na tela (UX do Streamlit)
if 'last_net' not in st.session_state:
    st.session_state['last_net'] = psutil.net_io_counters()
    st.session_state['last_time'] = time.time()

placeholder = st.empty()

while True:
    # 1. Coleta
    cpu = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory().percent
    net = psutil.net_io_counters()
    
    # 2. Atualiza Prometheus (Isso envia os dados para a porta 8000)
    CPU_GAUGE.set(cpu)
    MEM_GAUGE.set(mem)
    # Para Counters, usamos inc() com a diferença ou set() se for valor absoluto.
    # O Prometheus lida bem com Counters crescentes, mas aqui vamos usar o valor total absoluto:
    NET_SENT_COUNTER._value.set(net.bytes_sent) 
    NET_RECV_COUNTER._value.set(net.bytes_recv)

    # 3. Atualiza Dashboard Visual (Streamlit)
    with placeholder.container():
        kpi1, kpi2, kpi3 = st.columns(3)
        kpi1.metric("CPU", f"{cpu}%")
        kpi2.metric("Memória", f"{mem}%")
        
        # Calculo simples de velocidade para visualização
        bytes_sent_diff = net.bytes_sent - st.session_state['last_net'].bytes_sent
        speed_mb = round(bytes_sent_diff / 1024 / 1024, 2)
        kpi3.metric("Upload Speed", f"{speed_mb} MB/s")
        
        # Atualiza estado anterior
        st.session_state['last_net'] = net
        
        st.caption("✅ Métricas expostas em: http://localhost:8000")
        # Pequena pausa já é feita pelo psutil.cpu_percent(interval=1)