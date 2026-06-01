"""ChargeGrid Intelligence — Prova de Conceito Funcional (Sprint 2)

Protótipo (simulado) para demonstrar:
- Simulação de geração solar (kW) ao longo do tempo.
- Simulação de 2 EVSEs (carregadores) consumindo energia.
- Algoritmo DLM (Dynamic Load Management) ajustando potência para:
  - Não ultrapassar o limite contratado da rede.
  - Priorizar a energia solar disponível.

Execução:
    python prototype_code.py

Observação:
Este é um protótipo didático para execução no terminal.

Requisitos:
    Python 3.10+
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import math
import random
import time


# -----------------------------
# Configurações (PoC)
# -----------------------------

@dataclass(frozen=True)
class SimulationConfig:
    # "P" no README: limite contratado (kW)
    grid_contract_limit_kw: float = 30.0

    # Consumo base do prédio (kW) — "B" no README
    building_base_load_kw: float = 12.0

    # Duração e passo do loop
    tick_seconds: int = 1
    duration_seconds: int = 90

    # Potência máxima por carregador (kW)
    evse_max_power_kw: float = 11.0

    # Semente para reprodutibilidade (deixe None para aleatório)
    seed: int | None = 42

    # Parâmetros simples para simulação solar
    solar_peak_kw: float = 18.0
    solar_peak_at_second: int = 45
    solar_sigma_seconds: float = 18.0

    # Parâmetros simples para eventos de conexão
    evse_connect_probability_per_tick: float = 0.08
    evse_disconnect_probability_per_tick: float = 0.03


# -----------------------------
# Simulação Solar
# -----------------------------

class SolarSimulator:
    """Simula a geração solar como uma curva tipo "sino" (gaussiana) em função do tempo."""

    def __init__(self, cfg: SimulationConfig) -> None:
        self.cfg = cfg

    def generation_kw(self, t: int) -> float:
        # Gaussiana simples centrada no pico
        peak = self.cfg.solar_peak_kw
        mu = self.cfg.solar_peak_at_second
        sigma = self.cfg.solar_sigma_seconds
        value = peak * math.exp(-((t - mu) ** 2) / (2 * sigma**2))
        return max(0.0, value)


# -----------------------------
# EVSE (Carregadores)
# -----------------------------

@dataclass
class EVSE:
    evse_id: str
    connected: bool = False
    target_power_kw: float = 0.0
    applied_power_kw: float = 0.0
    energy_kwh: float = 0.0

    # Para métricas ao final (energia verde estimada)
    green_energy_kwh: float = 0.0

    def maybe_toggle_connection(self, rng: random.Random, cfg: SimulationConfig) -> None:
        if not self.connected:
            if rng.random() < cfg.evse_connect_probability_per_tick:
                self.connected = True
                # Ao conectar, pede aleatoriamente entre 7.4 kW e 11 kW
                self.target_power_kw = rng.choice([7.4, 11.0])
        else:
            if rng.random() < cfg.evse_disconnect_probability_per_tick:
                self.connected = False
                self.target_power_kw = 0.0
                self.applied_power_kw = 0.0

    def apply_power(self, power_kw: float) -> None:
        self.applied_power_kw = max(0.0, power_kw)

    def tick_energy(self, seconds: int, green_share: float) -> None:
        """Atualiza energia total e energia verde estimada.

        green_share deve estar no intervalo [0.0, 1.0].
        """
        delta_kwh = self.applied_power_kw * (seconds / 3600)
        self.energy_kwh += delta_kwh
        self.green_energy_kwh += delta_kwh * max(0.0, min(1.0, green_share))


# -----------------------------
# DLM (Dynamic Load Management)
# -----------------------------

class DLMEngine:
    """Distribui potência disponível entre os EVSEs.

    Objetivo:
      T = P - B + S
      - P: limite contratado
      - B: consumo do prédio
      - S: geração solar

    Depois distribui T entre carregadores ativos, limitado por:
      - demanda de cada EVSE (target_power_kw)
      - potência máxima por EVSE
      - T (total disponível)
    """

    def __init__(self, cfg: SimulationConfig) -> None:
        self.cfg = cfg

    def available_power_kw(self, building_load_kw: float, solar_kw: float) -> float:
        p = self.cfg.grid_contract_limit_kw
        return max(0.0, p - building_load_kw + solar_kw)

    def allocate(self, evses: list[EVSE], available_kw: float) -> None:
        active = [e for e in evses if e.connected]

        if not active:
            for e in evses:
                e.apply_power(0.0)
            return

        # Distribuição justa simples (equal share), respeitando demanda
        remaining_kw = max(0.0, available_kw)
        remaining = active[:]

        # Reset para evitar “carregar” valor anterior
        for e in evses:
            e.apply_power(0.0)

        while remaining and remaining_kw > 1e-6:
            share = remaining_kw / len(remaining)
            next_remaining: list[EVSE] = []

            for e in remaining:
                requested = min(e.target_power_kw, self.cfg.evse_max_power_kw)

                # Corrige bug: nunca pode alocar acima do que ainda falta para atingir o requested
                need = max(0.0, requested - e.applied_power_kw)
                give = min(need, share)

                e.apply_power(e.applied_power_kw + give)
                remaining_kw -= give

                # Se ainda não atingiu o que pediu, volta para próxima rodada
                if e.applied_power_kw + 1e-6 < requested:
                    next_remaining.append(e)

            # Evita loop infinito por precisão numérica
            if len(next_remaining) == len(remaining):
                break

            remaining = next_remaining


# -----------------------------
# Métricas de sustentabilidade (simples)
# -----------------------------

def estimate_green_percentage(total_ev_power_kw: float, solar_kw: float) -> float:
    if total_ev_power_kw <= 0:
        return 0.0
    # Assume que a energia solar é usada primeiro para suprir EV (simplificação)
    green_kw = min(total_ev_power_kw, solar_kw)
    return 100.0 * (green_kw / total_ev_power_kw)


def estimate_co2_avoided_kg(energy_kwh: float, grid_co2_factor_kg_per_kwh: float = 0.6) -> float:
    # Simplificação: se fosse “energia de rede”, teria esse fator.
    # Aqui tratamos como “quanto CO2 evitou” ao usar energia verde.
    return energy_kwh * grid_co2_factor_kg_per_kwh


# -----------------------------
# Util
# -----------------------------

def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def main() -> None:
    cfg = SimulationConfig()
    if cfg.seed is not None:
        rng = random.Random(cfg.seed)
    else:
        rng = random.Random()

    solar = SolarSimulator(cfg)
    dlm = DLMEngine(cfg)

    evses = [EVSE("EVSE-01"), EVSE("EVSE-02")]

    print("ChargeGrid Intelligence — PoC Sprint 2")
    print(
        f"Config: P={cfg.grid_contract_limit_kw:.1f}kW | B={cfg.building_base_load_kw:.1f}kW | EVSE_max={cfg.evse_max_power_kw:.1f}kW"
    )
    print("Rodando simulação no terminal...\n")

    for t in range(0, cfg.duration_seconds, cfg.tick_seconds):
        # 1) Atualiza eventos (conecta/desconecta)
        for e in evses:
            e.maybe_toggle_connection(rng, cfg)

        # 2) Lê geração solar e calcula potência disponível
        solar_kw = solar.generation_kw(t)
        building_kw = cfg.building_base_load_kw
        available_kw = dlm.available_power_kw(building_kw, solar_kw)

        # 3) DLM aloca potência para EVSEs
        dlm.allocate(evses, available_kw)

        # 4) Atualiza energia acumulada (kWh) + energia verde estimada
        total_ev_kw = sum(e.applied_power_kw for e in evses)
        green_kw = min(total_ev_kw, solar_kw)
        green_share = (green_kw / total_ev_kw) if total_ev_kw > 0 else 0.0

        for e in evses:
            e.tick_energy(cfg.tick_seconds, green_share=green_share)

        # 5) Métricas do tick
        green_pct = 100.0 * green_share if total_ev_kw > 0 else 0.0

        # 6) Log em estilo "operacional" (terminal)
        evse_status = " | ".join(
            f"{e.evse_id}: {'ON' if e.connected else 'OFF'} req={e.target_power_kw:>4.1f}kW appl={e.applied_power_kw:>4.1f}kW e={e.energy_kwh:>5.2f}kWh"
            for e in evses
        )

        print(
            f"[{iso_now()}] t={t:>3}s | Solar S={solar_kw:>5.1f}kW | Predio B={building_kw:>4.1f}kW | Disponivel T={available_kw:>5.1f}kW | EV_total={total_ev_kw:>5.1f}kW | Green={green_pct:>5.1f}%\n"
            f"    {evse_status}"
        )

        time.sleep(0.05)  # pequeno delay só pra leitura humana

    # Sumário final (baseado em energia acumulada)
    total_energy_kwh = sum(e.energy_kwh for e in evses)
    total_green_energy_kwh = sum(e.green_energy_kwh for e in evses)

    avg_green_pct = (100.0 * total_green_energy_kwh / total_energy_kwh) if total_energy_kwh > 0 else 0.0
    co2_avoided = estimate_co2_avoided_kg(total_green_energy_kwh)

    print("\n--- SUMÁRIO FINAL (PoC) ---")
    print(f"Energia total entregue aos EVs: {total_energy_kwh:.2f} kWh")
    print(f"Energia verde estimada: {total_green_energy_kwh:.2f} kWh")
    print(f"Percentual estimado de energia verde: {avg_green_pct:.1f}%")
    print(f"CO2 evitado (estimado): {co2_avoided:.2f} kg")


if __name__ == "__main__":
    main()
