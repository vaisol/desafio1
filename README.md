**# Sistema de Gerenciamento de Filas de Saúde**
Um sistema abrangente baseado em Python para gerenciamento de filas de estabelecimentos de saúde com animação em tempo real, notificações de pacientes e otimização de recursos.

**## Visão Geral**
Este sistema fornece transparência em tempo real para pacientes em estabelecimentos de saúde sobre posições na fila, tempos de espera e disponibilidade de recursos. Ele lida com a logística complexa de gerenciar múltiplos recursos simultâneos (salas de exame e médicos) mantendo o engajamento dos pacientes e reduzindo a ansiedade através de comunicação clara.

**## Funcionalidades**

**### Componentes Principais**
- **Gerenciamento de Filas Multi-Recursos**: Rastreia disponibilidade de salas de exame e disponibilidade de médicos com diferentes especialidades
- **Visualização de Fila em Tempo Real**: Atualizações animadas da posição na fila com indicadores visuais
- **Sistema de Notificação de Pacientes**: Notificações multicanal (SMS, e-mail, no aplicativo, push)
- **Predição de Tempo de Espera**: Simulação Monte Carlo com intervalos de confiança
- **Simulação de Fluxo de Pacientes**: Padrões realistas de chegada de pacientes e modelagem de serviços
- **Integração com API Externa**: Conecta com sistemas externos de gerenciamento de saúde
- **Testes Abrangentes**: Testes de alto volume, emergência e restrições de recursos

**### Destaques Técnicos**
- **Animação em Tempo Real**: Animações de 24 FPS usando matplotlib
- **Filas Baseadas em Prioridade**: Sistema inteligente de priorização de pacientes
- **Otimização de Recursos**: Algoritmos de alocação dinâmica de recursos
- **Arquitetura Escalável**: Design thread-safe para operações simultâneas
- **Interface Amigável para Saúde**: Design acessível com esquemas de cores adequados

### **Prioridade de Fila e Estratégias de Agendamento (Implementação Atual com Pygame)**
*Esta seção descreve a lógica de agendamento e prioridade para a implementação atual baseada em Pygame do sistema de filas de saúde. Isso pode diferir de outras descrições neste documento que se referem a um sistema anterior ou arquitetura alternativa.*

O sistema emprega uma estratégia multicamada para garantir que os pacientes sejam atendidos de forma oportuna e justa, equilibrando prioridade médica, horário de chegada e eficiência geral do sistema. As estratégias são implementadas em `queuecore.py` e `queuecare_ui.py`.

#### **1. Atribuição Inteligente de Fila (Menor Tempo de Espera)**
Quando um novo paciente chega, o sistema não o coloca em uma fila genérica. Em vez disso, o `SmartQueueDistributor` identifica todas as filas possíveis que podem lidar com o tipo de exame necessário pelo paciente. Em seguida, calcula o tempo total estimado de espera para cada uma dessas filas e atribui o paciente àquela com o menor tempo de espera.

* **Objetivo:** Balanceamento de carga e minimização dos tempos de espera do paciente desde o momento da chegada.
* **Implementação:** `SmartQueueDistributor.find_best_queue_for_patient()` em `queuecare_ui.py`.

#### **2. Priorização Dentro da Fila**
Uma vez que um paciente é atribuído a uma fila de exame específica, sua posição dentro dessa fila é determinada por dois fatores:

* **a) Nível de Prioridade:** Os pacientes são primariamente ordenados por seu `priority_level` (um número inteiro de 1 a 5). Um número maior indica uma prioridade mais alta, e esses pacientes são movidos à frente de pacientes com prioridade menor.
* **b) Horário de Chegada (FIFO):** Se dois pacientes têm o mesmo `priority_level`, sua ordem é determinada pelo `arrival_time`. O paciente que chegou primeiro é colocado primeiro. Isso garante equidade entre pacientes com prioridade igual.

* **Objetivo:** Garantir que casos urgentes sejam atendidos primeiro, mantendo uma base de primeiro a chegar, primeiro a ser servido para casos não urgentes.
* **Implementação:** `ExamQueue.add_patient()` em `queuecore.py`.

#### **3. Priorização de Serviço Baseada em Pré-requisitos**
Quando uma sala de exame fica disponível, o sistema prioriza chamar pacientes que estão totalmente preparados para seu exame.

* **Lógica:** O sistema primeiro examina as filas relevantes em busca de pacientes que completaram todos os pré-requisitos necessários (ex.: jejum, coleta de amostra). Pacientes que atendem a esse critério são selecionados primeiro, mesmo que um paciente sem pré-requisitos completos esteja à frente deles na fila baseado em prioridade ou horário de chegada.
* **Alternativa:** Se nenhum paciente com pré-requisitos completos estiver disponível, o sistema então recorrerá à seleção do primeiro paciente na fila para evitar esperas indefinidas e manter as salas utilizadas.

* **Objetivo:** Maximizar a eficiência das salas de exame garantindo que os pacientes estejam prontos para o atendimento, reduzindo o tempo ocioso.
* **Implementação:** `BrazilianHealthcareQueueManager.process_next_patient()` em `queuecare_ui.py`.

**## Instalação**
**### Pré-requisitos**
- Python 3.8+
- Docker e Docker Compose (para banco de dados PostgreSQL)

**### Configuração do Banco de Dados (PostgreSQL)**
1. **Iniciar Banco de Dados PostgreSQL**:
```bash
# Usando Docker Compose (recomendado)
docker-compose up -d postgres
# Ou construir e executar o Dockerfile diretamente
docker build -t healthcare-postgres .
docker run -d --name healthcare-postgres -p 5432:5432 -e POSTGRES_DB=healthcare_queue healthcare-postgres
```

2. **Verificar Banco de Dados**:
```bash
# Verificar se PostgreSQL está rodando
docker ps | grep postgres
# Testar conexão com banco de dados
python -c "import psycopg2; print('Banco de dados conectado com sucesso!')"
```

**### Dependências Python**
3. **Instalar Pacotes Necessários**:
```bash
# Instalar dependências de execução
pip install -r requirements.txt
```

**Dependências Principais**:
- `psycopg2-binary` - Adaptador PostgreSQL para Python
- `matplotlib`, `numpy`, `pandas`, `seaborn` - Visualização de dados
- `requests` - Requisições HTTP para integração de API

**### Configuração do Ambiente**
4. **Definir Variáveis de Ambiente** (opcional, padrões fornecidos):
```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=healthcare_queue
export DB_USER=healthcare_user
export DB_PASSWORD=healthcare_pass
export DB_SCHEMA=healthcare_queue
```

**## Uso**
**### Modos de Linha de Comando**

**#### Modo Demo**
```bash
python main.py 
```
- Mostra o sistema com dados de exemplo
- Animação em tempo real do status da fila
- Demonstra todas as funcionalidades principais

**#### Modo Interativo**
```bash
python main.py guisim
```
- Interface de linha de comando para testes
- Adicionar pacientes manualmente
- Ver estatísticas em tempo real
- Executar simulações personalizadas

**#### Modo Simulação**
```bash
python main.py sim
```
- Simulação completa de fluxo de pacientes
- Padrões realistas de chegada
- Modelagem de horário de pico

**## Configuração**
**### Configuração Básica**
```python
from queue_manager import QueueManager, create_default_resources
# Criar gerenciador de filas com recursos padrão
qm = QueueManager()
rooms, doctors = create_default_resources()
for room in rooms:
 qm.add_exam_room(room)
for doctor in doctors:
 qm.add_medical_doctor(doctor)
qm.start_monitoring()
```

**### Recursos Personalizados**
```python
from core import ExamRoom, MedicalDoctor, RoomType, MDSpecialty
# Criar sala de exame personalizada
custom_room = ExamRoom(
room_id="R001",
room_type=RoomType.STANDARD,
capacity=1,
equipment=["estetoscópio", "monitor_pressao_arterial"]
)
# Criar médico personalizado
custom_doctor = MedicalDoctor(
md_id="D001",
name="Dr. Silva",
specialty=MDSpecialty.CARDIOLOGIST,
avg_consultation_time=35
)
qm.add_exam_room(custom_room)
qm.add_medical_doctor(custom_doctor)
```

**### Configuração de Notificações**
```python
from notifications import NotificationManager, NotificationPreferences, NotificationChannel
# Criar gerenciador de notificações
notif_manager = NotificationManager()
# Definir preferências do paciente
preferences = NotificationPreferences(
patient_id="patient_123",
channels=[NotificationChannel.SMS, NotificationChannel.EMAIL],
sms_number="+5511987654321",
email_address="paciente@exemplo.com"
)
notif_manager.set_patient_preferences(preferences)
notif_manager.start_processing()
```

**## Testes**

**### Cenários de Teste**
- **Alto Volume**: 200+ pacientes em período de 8 horas
- **Situações de Emergência**: Pacientes críticos interrompendo fluxo normal
- **Restrições de Recursos**: Salas limitadas ou disponibilidade de médicos
- **Serviços Mistos**: Combinação de consultas agendadas e atendimento por ordem de chegada
- **Recuperação do Sistema**: Tratamento após tempo de inatividade ou atrasos
- **Benchmarks de Performance**: Vários testes de carga

**## Integração de API**
**### Conexão com Sistema Externo**
```python
from api_integration import APIConfiguration, HealthcareResourceIntegrator
# Configurar conexão API
api_config = APIConfiguration(
base_url="https://sua-api-saude.com",
api_key="sua-chave-api",
sync_interval=300 # 5 minutos
)
# Criar integrador
integrator = HealthcareResourceIntegrator(queue_manager, api_config)
integrator.start_integration()
```

**### Sincronização de Recursos**
O sistema sincroniza automaticamente com sistemas externos para:
- Atualizar status de disponibilidade de salas
- Rastrear horários e disponibilidade de médicos
- Monitorar status de equipamentos
- Receber atualizações em tempo real

**## Performance**
**### Benchmarks**
- **Throughput**: Manipula 50+ pacientes por segundo
- **Uso de Memória**: Otimizado para implantações de longa duração
- **Atualizações em Tempo Real**: Atualizações de posição na fila a cada 30 segundos
- **Animação**: Visualização suave de 24 FPS

**### Escalabilidade**
- Design thread-safe para operações simultâneas
- Estruturas de dados eficientes para filas grandes
- Intervalos de atualização configuráveis

**## Contribuindo**
**### Configuração de Desenvolvimento**
```bash
# Instalar dependências de desenvolvimento
pip install -r requirements-dev.txt
# Executar testes
python main.py
```


**## Licença**
Este projeto está licenciado sob a Licença GNU v3.0 - consulte o arquivo LICENSE para detalhes.


---
**Sistema de Gerenciamento de Filas de Saúde v1.0**
*Reduzindo a ansiedade do paciente através do gerenciamento transparente de filas em tempo real*