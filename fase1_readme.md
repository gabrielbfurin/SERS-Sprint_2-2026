ChargeGrid Intelligence — Prova de Conceito Funcional (Sprint 08)
Plataforma de Gestão Inteligente de Eletropostos Comerciais focada em Eficiência Energética e Sustentabilidade.

1. Arquitetura Técnica Detalhada
A Prova de Conceito (PoC) do ChargeGrid Intelligence foi projetada utilizando uma arquitetura orientada a eventos e serviços modulares, garantindo escalabilidade, interoperabilidade e otimização do consumo energético.

Camadas do Sistema
Camada de Borda (Edge / Hardware Integration):

Inversor Solar (GoodWe): Coleta dados de geração fotovoltaica em tempo real.

Eletropostos (EVSE): Simulação de carregadores inteligentes comunicando-se através do protocolo padrão OCPP 1.6J/2.0.1 sobre WebSockets.

Camada de Orquestração e Backend (Python Core):

Servidor Central OCPP (Python/WebSockets): Gerencia o ciclo de vida das recargas (BootNotification, StartTransaction, MeterValues, StopTransaction).

Motor de Controle de Demanda (DLM - Dynamic Load Management): Algoritmo responsável por calcular, a cada segundo, a potência máxima que pode ser injetada nos veículos sem violar o limite contratado e priorizando a energia solar disponível.

Camada de Persistência e Monitoramento:

Registro de logs de transações, consumo (kWh), tarifa aplicada e métricas de pegada de carbono evitada.

Diagrama de Arquitetura da PoC
Snippet de código
graph TD
    subgraph Geração Renovável
        Solar[Painel + Inversor Fotovoltaico GoodWe]
    end

    subgraph Core_System [ChargeGrid Backend - Python]
        DLM[Motor DLM & Algoritmo de Eficiência]
        Tarifas[Módulo de Tarifação TOU / Dinâmica]
        WS[Servidor WebSocket OCPP]
    end

    subgraph Infraestrutura_Eletroposto
        C1[Carregador EV 01]
        C2[Carregador EV 02]
    end

    Solar -->|Métricas de Geração kW via MODBUS| DLM
    DLM -->|Cálculo de Potência Disponível| WS
    WS -->|Smart Charging Profile / OCPP| C1
    WS -->|Smart Charging Profile / OCPP| C2
    C1 -->|MeterValues kWh| Tarifas
    C2 -->|MeterValues kWh| Tarifas
2. Justificativa Técnica: Eficiência Energética e Sustentabilidade
A escolha dos componentes e da estrutura de software baseia-se estritamente em critérios ecológicos (Green IT):

Python no Core Business: A leveza na execução de scripts assíncronos (com asyncio e websockets) consome menos recursos de hardware (CPU/RAM) do servidor, reduzindo indiretamente a pegada de carbono da infraestrutura de nuvem.

Protocolos Abertos (OCPP): A escolha do OCPP evita o vendor lock-in de fabricantes e mitiga o descarte precoce de hardware (lixo eletrônico). Carregadores de marcas diferentes podem ser reaproveitados e integrados à mesma inteligência.

A Essencialidade do DLM (Dynamic Load Management): Sem o DLM, recargas simultâneas ultrapassariam o limite contratado de energia, causando quedas e multas. O DLM monitora a capacidade ociosa e ajusta via software a corrente dos carregadores, eliminando a necessidade de grandes reformas na infraestrutura elétrica.

Peak Shaving e Deslocamento de Carga: O sistema monitora o inversor solar; se há um pico de produção (ex: meio-dia), o sistema eleva a potência de carregamento dos carros para absorver a energia limpa local. Nos horários de pico da rede (onde termelétricas poluentes são acionadas), o sistema reduz a demanda.

3. Diagramas de Operação e Lógica
Fluxo de Transação OCPP
Ciclo de vida da mensageria para garantir a segurança e a tarifação:

Snippet de código
sequenceDiagram
    autonumber
    participant EV as Carregador (EVSE)
    participant Central as ChargeGrid Central System
    participant DB as Banco de Dados

    EV->>Central: Authorize.req (UID do Cartão RFID)
    Central-->>EV: Authorize.conf (IdTagInfo: Allowed)
    
    EV->>Central: StartTransaction.req (Autorização)
    Central->>DB: Registra início da sessão e Timestamp
    Central-->>EV: StartTransaction.conf (Status: Accepted)
    
    loop Monitoramento
        EV->>Central: MeterValues (Consumo em kWh atual)
    end
    
    EV->>Central: StopTransaction.req (Fim da recarga)
    Central->>DB: Calcula kWh consumido e processa tarifação
    Central-->>EV: StopTransaction.conf (Fechamento)
Fluxo do Algoritmo DLM
Lógica contínua para proteção elétrica e priorização sustentável:

Snippet de código
graph TD
    A[Início do Ciclo] --> B[Ler Limite Contratado da Rede P]
    B --> C[Ler Consumo Atual do Prédio B]
    C --> D[Ler Geração Solar Atual S]
    D --> E[Calcular Potência Disponível: T = P - B + S]
    E --> F{Carregadores Ativos?}
    F -- Sim --> H[Ajustar limite e enviar comando OCPP SetChargingProfile]
    F -- Não --> G[Aguardar Próximo Ciclo]
    H --> G
4. Modelagem e Validação de Dados (Simulação da PoC)
Para comprovar a viabilidade prática sem hardware físico complexo, os dados serão gerados de forma sintética no arquivo prototype_code.py (Fase 2).

Estratégia de Simulação
Simulação Solar: Geração de uma curva de produção solar baseada no horário (pico de radiação entre 11h e 14h).

Simulação de Demanda: Eventos aleatórios de conexão de veículos elétricos requisitando potências variadas (Ex: 7.4 kW, 11 kW).

Formato de Dados (JSON)
Exemplo de telemetria simulada trocada entre as partes:

Entrada (Leitura do Carregador - MeterValues):

JSON
{
  "connectorId": 1,
  "transactionId": 4589,
  "meterValue": [
    {
      "timestamp": "2026-05-31T12:00:05Z",
      "sampledValue": [
        { "value": "22.5", "unit": "kWh", "measurand": "Energy.Active.Import.Register" },
        { "value": "11.0", "unit": "kW", "measurand": "Power.Active.Import" }
      ]
    }
  ]
}
Saída (Métricas Consolidadas ao Final da Recarga):

JSON
{
  "transaction_id": 4589,
  "duration_minutes": 120,
  "total_energy_kwh": 22.0,
  "green_energy_percentage": 85.0,
  "co2_avoided_kg": 13.2,
  "cost_saved_brl": 15.40
}
5. Instruções de Uso
Passos para reproduzir a simulação do protótipo funcional:

Pré-requisitos: Python 3.10 ou superior.

Instalação de Dependências:

Bash
pip install websockets
Execução:

Bash
python prototype_code.py
Resultados Esperados: O console exibirá as conexões simuladas, os cálculos de potência em tempo real (DLM atuando) e o log final com as métricas de sustentabilidade (CO₂ evitado e uso de energia renovável).