import streamlit as st
import paramiko
import time
import pandas as pd
from prometheus_client import start_http_server, Gauge, REGISTRY

# --- 1. CONFIGURAÇÃO DAS MÉTRICAS (Protegido contra Duplicidade) ---
@st.cache_resource
def iniciar_recursos_prometheus():
    """Inicia o servidor e define as métricas apenas uma vez."""
    # Limpa registros antigos se houver (útil durante o desenvolvimento)
    for collector in list(REGISTRY._collector_to_names.keys()):
        REGISTRY.unregister(collector)
        
    metricas = {
        'cpu': Gauge('rocky_cpu_usage', 'Uso de CPU em %'),
        'mem': Gauge('rocky_mem_usage', 'Uso de Memória em %'),
        'disk': Gauge('rocky_disk_usage', 'Uso de Disco / em %')
    }
    
    try:
        start_http_server(8000)
    except OSError:
        pass # Servidor já rodando
        
    return metricas
host = "192.168.0.132"
user = "felipemgr"
password = "felipemgr"

# --- 2. CONEXÃO SSH (Cacheada no Session State) ---
def get_ssh_client(host, user, password):
    if 'ssh_client' not in st.session_state:
        try:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            client.connect(host, username=user, password=password, timeout=10)
            st.session_state.ssh_client = client
        except Exception as e:
            st.error(f"Falha na conexão SSH: {e}")
            return None
    return st.session_state.ssh_client

# --- 3. COLETA DE DADOS (Otimizada para Rocky Linux) ---
def coletar_dados_rocky(ssh):
    """Executa comandos nativos do Rocky Linux para pegar métricas puras."""
    
    # CPU: vmstat é mais estável que o top para scripts. 
    # Pegamos a última coluna (id - idle) da segunda linha gerada pelo vmstat.
    cmd_cpu = "vmstat 1 2 | tail -1 | awk '{print 100 - $15}'"
    
    # MEMÓRIA: Usando 'free' de forma robusta
    cmd_mem = "free | grep Mem | awk '{print $3/$2 * 100.0}'"
    
    # DISCO: Uso da partição raiz
    cmd_disk = "df / | tail -1 | awk '{print $5}' | sed 's/%//'"

    try:
        # Execução em lote para performance
        stdin, stdout, stderr = ssh.exec_command(f"{cmd_cpu} && {cmd_mem} && {cmd_disk}")
        saida = stdout.read().decode().strip().split('\n')
        
        # Tratamento de segurança para conversão numérica
        cpu = float(saida[0].replace(',', '.'))
        mem = float(saida[1].replace(',', '.'))
        disk = float(saida[2].replace(',', '.'))
        
        return cpu, mem, disk
    except Exception as e:
        # Se a conexão cair, removemos do estado para forçar reconexão
        if 'ssh_client' in st.session_state:
            del st.session_state.ssh_client
        return None

# --- 4. DASHBOARD STREAMLIT ---
st.set_page_config(page_title="Rocky Linux Monitor", layout="wide")
st.title("🗄️ Monitoramento Agentless: Rocky Linux")

# Sidebar para credenciais
with st.sidebar:
    st.header("Conexão")
    host = st.text_input("IP do Servidor", "192.168.1.50")
    user = st.text_input("Usuário", "root")
    pw = st.text_input("Senha", type="password")
    intervalo = st.slider("Intervalo (segundos)", 2, 30, 5)

# Inicializa métricas
metricas_prom = iniciar_recursos_prometheus()

if st.button("Iniciar Monitoramento") or 'monitoring' in st.session_state:
    st.session_state.monitoring = True
    ssh = get_ssh_client(host, user, pw)
    
    if ssh:
        placeholder = st.empty()
        
        while True:
            dados = coletar_dados_rocky(ssh)
            
            if dados:
                cpu, mem, disk = dados
                
                # Atualiza Prometheus (Porta 8000)
                metricas_prom['cpu'].set(cpu)
                metricas_prom['mem'].set(mem)
                metricas_prom['disk'].set(disk)
                
                # Atualiza Interface Streamlit
                with placeholder.container():
                    col1, col2, col3 = st.columns(3)
                    col1.metric("CPU", f"{cpu:.1f}%")
                    col2.metric("Memória", f"{mem:.1f}%")
                    col3.metric("Disco (/)", f"{disk:.1f}%")
                    
                    st.write(f"📡 Métricas expostas em `http://localhost:8000/metrics`")
                    st.caption(f"Última leitura: {time.strftime('%H:%M:%S')}")
            else:
                st.warning("Reconectando ao servidor...")
                break # Sai do loop para tentar reconectar na próxima iteração
                
            time.sleep(intervalo)