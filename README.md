# ChargeGrid Intelligence — Prova de Conceito Funcional (Sprint 2)

Plataforma de Gestão Inteligente de Eletropostos Comerciais focada em Eficiência Energética e Sustentabilidade.

---

## Objetivo da PoC

Demonstrar a viabilidade técnica inicial de um sistema que:

- Otimiza o carregamento de veículos elétricos priorizando a energia solar disponível.
- Mantém o consumo dentro do limite de demanda contratado, evitando ultrapassagens.
- Gera dados (reais ou simulados) para evidenciar aplicação prática e métricas de sustentabilidade.

---

## 1. Arquitetura Técnica Detalhada

A Prova de Conceito (PoC) do ChargeGrid Intelligence foi projetada utilizando uma arquitetura orientada a eventos e serviços modulares, garantindo escalabilidade, interoperabilidade e otimização do consumo energético.

### Camadas do Sistema

#### 1) Camada de Borda (Edge / Hardware Integration)

- **Inversor Solar (GoodWe):** coleta dados de geração fotovoltaica em tempo real.
- **Eletropostos (EVSE):** simulação de carregadores inteligentes comunicando-se através do protocolo padrão **OCPP 1.6J/2.0.1** sobre **WebSockets**.

#### 2) Camada de Orquestração e Backend (Python Core)

- **Servidor Central OCPP (Python/WebSockets):** gerencia o ciclo de vida das recargas (`BootNotification`, `StartTransaction`, `MeterValues`, `StopTransaction`).
- **Motor de Controle de Demanda (DLM - Dynamic Load Management):** algoritmo responsável por calcular, a cada segundo, a potência máxima que pode ser injetada nos veículos sem violar o limite contratado e priorizando a energia solar disponível.

#### 3) Camada de Persistência e Monitoramento

- Registro de logs de transações, consumo (kWh), tarifa aplicada e métricas de pegada de carbono evitada.

### Diagrama de Arquitetura da PoC

Abaixo, o fluxo de dados entre os componentes focado no balanceamento de carga baseado na produção de energia renovável:

```mermaid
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
```

---

## 2. Justificativa Técnica: Eficiência Energética e Sustentabilidade

A escolha dos componentes e da estrutura de software baseia-se estritamente em critérios ecológicos (Green IT).

- **Python no Core Business:** a execução de scripts assíncronos (com `asyncio` e `websockets`) tende a demandar menos recursos de hardware (CPU/RAM) em prototipagem, reduzindo indiretamente a pegada de carbono da infraestrutura.

- **Protocolos Abertos (OCPP):** a escolha do OCPP evita *vendor lock-in* e mitiga o descarte precoce de hardware (lixo eletrônico). Carregadores de fabricantes diferentes podem ser reaproveitados e integrados à mesma inteligência.

- **Essencialidade do DLM (Dynamic Load Management):** sem DLM, recargas simultâneas podem ultrapassar o limite contratado de energia, causando quedas e multas. O DLM monitora a capacidade ociosa e ajusta via software a corrente dos carregadores, eliminando a necessidade de grandes reformas na infraestrutura elétrica.

- **Peak Shaving e Deslocamento de Carga:** o sistema monitora a geração solar; se há pico de produção (ex.: meio-dia), o sistema eleva a potência de carregamento para absorver energia limpa local. Em horários de pico da rede (maior acionamento de fontes fósseis), o sistema reduz a demanda.

---

## 3. Diagramas de Operação e Lógica

### 3.1 Fluxo de Transação OCPP

Ciclo de vida de mensageria para garantir a segurança e a tarifação:

```mermaid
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
```

### 3.2 Fluxo do Algoritmo DLM

Lógica contínua para proteção elétrica e priorização sustentável:

```mermaid
graph TD
    A[Início do Ciclo] --> B[Ler Limite Contratado da Rede P]
    B --> C[Ler Consumo Atual do Prédio B]
    C --> D[Ler Geração Solar Atual S]
    D --> E[Calcular Potência Disponível: T = P - B + S]
    E --> F{Carregadores Ativos?}
    F -- Sim --> H[Ajustar limite e enviar comando OCPP SetChargingProfile]
    F -- Não --> G[Aguardar Próximo Ciclo]
    H --> G
```

---

## 4. Modelagem e Validação de Dados (Simulação da PoC)

Para comprovar a viabilidade prática sem hardware físico complexo, os dados serão gerados de forma sintética no arquivo `prototype_code.py` (Fase 2).

### Estratégia de Simulação

- **Simulação Solar:** geração de uma curva de produção solar baseada no horário (pico de radiação entre 11h e 14h).
- **Simulação de Demanda:** eventos aleatórios de conexão de veículos elétricos requisitando potências variadas (ex.: 7.4 kW, 11 kW).

### Formato de Dados (JSON)

Exemplo de telemetria simulada trocada entre as partes.

**Entrada (Leitura do Carregador - `MeterValues`):**

```json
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
```

**Saída (Métricas Consolidadas ao Final da Recarga):**

```json
{
  "transaction_id": 4589,
  "duration_minutes": 120,
  "total_energy_kwh": 22.0,
  "green_energy_percentage": 85.0,
  "co2_avoided_kg": 13.2,
  "cost_saved_brl": 15.40
}
```

---

## 5. Instruções de Uso

Passos para reproduzir a simulação do protótipo funcional.

### Pré-requisitos

- Python 3.10 ou superior.

### Instalação de dependências

```bash
pip install websockets
```

### Execução

> Observação: o arquivo `prototype_code.py` será criado na Fase 2 (protótipo funcional).

```bash
python prototype_code.py
```

### Resultados esperados

O console exibirá as conexões simuladas, os cálculos de potência em tempo real (DLM atuando) e o log final com as métricas de sustentabilidade (CO₂ evitado e uso de energia renovável).

---

## 6. Métricas de Sucesso da PoC

- O sistema mantém o consumo dentro do limite contratado (sem ultrapassagens).
- Prioriza o uso da energia solar disponível durante o carregamento.
- Gera dados e logs auditáveis por sessão.
- Produz métricas de sustentabilidade (ex.: percentual de energia verde e CO₂ evitado).
