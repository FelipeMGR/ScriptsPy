import streamlit as st
import psutil
import time
import pandas as pd

# Configuração da página
st.set_page_config(
    page_title="Monitor de Sistema Python",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Dashboard de Monitoramento em Tempo Real")

# Função para pegar métricas do sistema
def get_system_metrics():
    # CPU
    cpu_percent = psutil.cpu_percent(interval=1)
    
    # Memória
    mem = psutil.virtual_memory()
    mem_percent = mem.percent
    
    # Rede (Bytes enviados e recebidos)
    net = psutil.net_io_counters()
    
    return cpu_percent, mem_percent, net

# Containers para organizar o layout (Grid)
placeholder = st.empty()

# Listas para armazenar histórico (para os gráficos)
# Em um projeto real, você usaria um banco de dados
history_cpu = []
history_mem = []

# Loop principal de atualização
while True:
    cpu, mem, net = get_system_metrics()
    
    # Adicionando ao histórico (mantendo apenas os últimos 50 pontos)
    history_cpu.append(cpu)
    history_mem.append(mem)
    if len(history_cpu) > 50:
        history_cpu.pop(0)
        history_mem.pop(0)

    # Convertendo bytes para MB
    bytes_sent_mb = round(net.bytes_sent / (1024 * 1024), 2)
    bytes_recv_mb = round(net.bytes_recv / (1024 * 1024), 2)

    with placeholder.container():
        # Linha 1: Métricas Principais (KPIs)
        col1, col2, col3, col4 = st.columns(4)
        
        col1.metric(label="Uso de CPU", value=f"{cpu}%", delta=f"{cpu - history_cpu[-2]:.1f}%" if len(history_cpu) > 1 else None)
        col2.metric(label="Uso de Memória", value=f"{mem}%", delta_color="inverse")
        col3.metric(label="Rede Enviada (Total)", value=f"{bytes_sent_mb} MB")
        col4.metric(label="Rede Recebida (Total)", value=f"{bytes_recv_mb} MB")

        # Linha 2: Gráficos
        st.markdown("### Histórico de Consumo")
        chart_col1, chart_col2 = st.columns(2)
        
        with chart_col1:
            st.markdown("**CPU (%)**")
            st.line_chart(pd.DataFrame(history_cpu, columns=["CPU"]))
            
        with chart_col2:
            st.markdown("**Memória (%)**")
            st.line_chart(pd.DataFrame(history_mem, columns=["Memória"]))
            
        time.sleep(1) # Atualiza a cada 1 segundo

