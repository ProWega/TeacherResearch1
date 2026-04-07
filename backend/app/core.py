from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator


class Role(str, Enum):
    BROKER = "broker"
    TRANSLATOR = "translator"
    TEACHER = "teacher"


class ShockType(str, Enum):
    ATTRITION = "attrition"
    BUREAUCRATIC_SPIKE = "bureaucratic_spike"
    PRESTIGE_LOSS = "prestige_loss"
    BUDGET_CUT = "budget_cut"
    TARGETED_ROLE_LOSS = "targeted_role_loss"
    REFORM = "reform"


class DisruptionReason(str, Enum):
    RESOURCE_FAILURE = "resource_failure"
    ROLE_COLLAPSE = "role_collapse"
    BURNOUT_COLLAPSE = "burnout_collapse"
    COMBINED = "combined"


class RoleCounts(BaseModel):
    brokers: int = Field(ge=0, default=4)
    translators: int = Field(ge=0, default=8)
    teachers: int = Field(ge=0, default=28)

    @property
    def total(self) -> int:
        return self.brokers + self.translators + self.teachers


class CapitalsInit(BaseModel):
    cultural_mean: float = Field(ge=0.0, le=1.0, default=0.62)
    symbolic_mean: float = Field(ge=0.0, le=1.0, default=0.38)
    institutional_mean: float = Field(ge=0.0, le=1.0, default=0.31)
    energy_mean: float = Field(ge=0.0, le=1.0, default=0.70)
    burnout_mean: float = Field(ge=0.0, le=1.0, default=0.10)
    orientation_mean: float = Field(ge=0.0, le=1.0, default=0.35)
    std: float = Field(gt=0.0, le=0.50, default=0.12)


class MinorFrictionsConfig(BaseModel):
    probability: float = Field(ge=0.0, le=1.0, default=0.15)
    paperwork_increase: float = Field(ge=0.0, le=1.0, default=0.04)
    conflict_probability: float = Field(ge=0.0, le=1.0, default=0.05)
    max_monthly_exit: int = Field(ge=0, default=1)


class MajorShockConfig(BaseModel):
    tick: int = Field(ge=1, default=24)
    type: ShockType = ShockType.ATTRITION
    target: str = Field(default="all")
    share: float = Field(ge=0.0, le=1.0, default=0.20)


class RecruitmentConfig(BaseModel):
    broker_base: float = Field(ge=0.0, le=1.0, default=0.12)
    translator_base: float = Field(ge=0.0, le=1.0, default=0.25)
    teacher_base: float = Field(ge=0.0, le=1.0, default=0.55)
    grace_period: int = Field(ge=1, default=3)

    def for_role(self, role: Role) -> float:
        if role == Role.BROKER:
            return self.broker_base
        if role == Role.TRANSLATOR:
            return self.translator_base
        return self.teacher_base


class EnvironmentConfig(BaseModel):
    labor_market_quality: float = Field(ge=0.0, le=1.0, default=0.52)
    profession_status: float = Field(ge=0.0, le=1.0, default=0.43)
    policy_pressure: float = Field(ge=0.0, le=1.0, default=0.61)
    salary_regime: float = Field(ge=0.0, le=1.0, default=0.45)
    reform_intensity: float = Field(ge=0.0, le=1.0, default=0.25)


class ThresholdsConfig(BaseModel):
    phi_min: float = Field(default=0.10)
    output_min: float = Field(default=0.10)
    burnout_max: float = Field(default=0.90)


class ScenarioConfig(BaseModel):
    ticks: int = Field(ge=12, default=60)
    n_collectives: int = Field(ge=1, default=100)
    seed: int = Field(default=42)
    roles: RoleCounts = Field(default_factory=RoleCounts)
    capitals_init: CapitalsInit = Field(default_factory=CapitalsInit)
    collective_orientation: float = Field(ge=0.0, le=1.0, default=0.35)
    initial_pedagogical_stock: float = Field(ge=0.0, default=0.55)
    initial_budget_resource: float = Field(ge=0.0, default=0.55)
    initial_legitimacy: float = Field(ge=0.0, le=1.0, default=0.50)
    initial_workload_pressure: float = Field(ge=0.0, le=1.0, default=0.45)
    minor_frictions: MinorFrictionsConfig = Field(default_factory=MinorFrictionsConfig)
    major_shock: MajorShockConfig = Field(default_factory=MajorShockConfig)
    recruitment: RecruitmentConfig = Field(default_factory=RecruitmentConfig)
    environment: EnvironmentConfig = Field(default_factory=EnvironmentConfig)
    thresholds: ThresholdsConfig = Field(default_factory=ThresholdsConfig)

    @model_validator(mode="after")
    def validate_major_shock_tick(self) -> "ScenarioConfig":
        if self.major_shock.tick > self.ticks:
            raise ValueError("major_shock.tick must be <= ticks")
        if self.roles.total == 0:
            raise ValueError("At least one role must have a non-zero initial count")
        return self


@dataclass
class TeacherAgent:
    teacher_id: int
    collective_id: int
    role: Role
    cultural_capital: float
    symbolic_capital: float
    institutional_capital: float
    energy: float
    burnout: float
    orientation: float
    tenure: int = 0
    is_active: bool = True
    newcomer: bool = False
    availability: int = 1
    exit_risk: float = 0.0

    def capital_total(self) -> float:
        return (
            self.cultural_capital
            + self.symbolic_capital
            + self.institutional_capital
        ) / 3.0


@dataclass
class CollectiveState:
    collective_id: int
    teachers: list[TeacherAgent] = field(default_factory=list)
    pedagogical_stock: float = 0.55
    budget_resource: float = 0.55
    legitimacy: float = 0.50
    workload_pressure: float = 0.45
    bureaucratic_pressure: float = 0.20
    collective_orientation: float = 0.35
    functional_output: float = 0.0
    aggregate_burnout: float = 0.0
    newcomer_share: float = 0.0
    integral_reproduction_capacity: float = 0.0
    is_active_collective: bool = True
    disruption_reason: DisruptionReason | None = None
    disrupted_tick: int | None = None
    missing_role_ticks: dict[Role, int] = field(
        default_factory=lambda: {
            Role.BROKER: 0,
            Role.TRANSLATOR: 0,
            Role.TEACHER: 0,
        }
    )

    def active_teachers(self) -> list[TeacherAgent]:
        return [t for t in self.teachers if t.is_active]

    def active_by_role(self, role: Role) -> list[TeacherAgent]:
        return [t for t in self.teachers if t.is_active and t.role == role]


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def sample_bounded_normal(rng: random.Random, mean: float, std: float) -> float:
    return clamp(rng.gauss(mean, std))


class SimulationEngine:
    def __init__(self, config: ScenarioConfig):
        self.config = config
        self.rng = random.Random(config.seed)
        self.tick = 0
        self.collectives: list[CollectiveState] = []
        self.metrics: list[dict[str, Any]] = []
        self._teacher_counter = 0

    def setup(self) -> None:
        self.collectives = []
        self.metrics = []
        self.tick = 0
        self._teacher_counter = 0

        for collective_id in range(self.config.n_collectives):
            collective = CollectiveState(
                collective_id=collective_id,
                pedagogical_stock=self.config.initial_pedagogical_stock,
                budget_resource=self.config.initial_budget_resource,
                legitimacy=self.config.initial_legitimacy,
                workload_pressure=self.config.initial_workload_pressure,
                collective_orientation=self.config.collective_orientation,
            )
            collective.teachers.extend(self._spawn_initial_teachers(collective_id))
            self._refresh_collective_state(collective)
            self.collectives.append(collective)

        self.collect_metrics()

    def _spawn_initial_teachers(self, collective_id: int) -> list[TeacherAgent]:
        teachers: list[TeacherAgent] = []
        role_map = {
            Role.BROKER: self.config.roles.brokers,
            Role.TRANSLATOR: self.config.roles.translators,
            Role.TEACHER: self.config.roles.teachers,
        }
        for role, count in role_map.items():
            for _ in range(count):
                self._teacher_counter += 1
                teachers.append(
                    TeacherAgent(
                        teacher_id=self._teacher_counter,
                        collective_id=collective_id,
                        role=role,
                        cultural_capital=sample_bounded_normal(self.rng, self.config.capitals_init.cultural_mean, self.config.capitals_init.std),
                        symbolic_capital=sample_bounded_normal(self.rng, self.config.capitals_init.symbolic_mean, self.config.capitals_init.std),
                        institutional_capital=sample_bounded_normal(self.rng, self.config.capitals_init.institutional_mean, self.config.capitals_init.std),
                        energy=sample_bounded_normal(self.rng, self.config.capitals_init.energy_mean, self.config.capitals_init.std),
                        burnout=sample_bounded_normal(self.rng, self.config.capitals_init.burnout_mean, self.config.capitals_init.std / 2),
                        orientation=sample_bounded_normal(self.rng, self.config.capitals_init.orientation_mean, self.config.capitals_init.std),
                    )
                )
        return teachers

    def run(self, n_ticks: int | None = None) -> list[dict[str, Any]]:
        if not self.collectives:
            self.setup()
        total_ticks = n_ticks or self.config.ticks
        for _ in range(total_ticks):
            self.step()
        return self.metrics

    def step(self) -> None:
        self.tick += 1
        for collective in self.collectives:
            if not collective.is_active_collective:
                continue
            self.external_capital_acquisition(collective)
            self.translation(collective)
            self.classroom_enactment(collective)
            self.reproduction_accounting(collective)
            self.apply_minor_frictions(collective)
            self.exit_and_recruitment(collective)
            if self.tick == self.config.major_shock.tick:
                self.apply_major_shock(collective)
            self._refresh_collective_state(collective)
            self._check_disruption(collective)
        self.collect_metrics()

    def external_capital_acquisition(self, collective: CollectiveState) -> None:
        brokers = collective.active_by_role(Role.BROKER)
        if not brokers:
            return
        for broker in brokers:
            score = (
                0.35 * broker.cultural_capital
                + 0.30 * broker.symbolic_capital
                + 0.20 * broker.institutional_capital
                + 0.15 * self.config.environment.profession_status
                - 0.20 * self.config.environment.policy_pressure
                - 0.10 * collective.workload_pressure
            )
            if self.rng.random() < clamp(score):
                collective.budget_resource += 0.02
                collective.legitimacy = clamp(collective.legitimacy + 0.01)
                collective.pedagogical_stock += 0.01
                broker.symbolic_capital = clamp(broker.symbolic_capital + 0.01)
            else:
                broker.energy = clamp(broker.energy - 0.01)

    def translation(self, collective: CollectiveState) -> None:
        translators = collective.active_by_role(Role.TRANSLATOR)
        if not translators:
            return
        avg_capacity = sum((t.cultural_capital + t.energy + (1.0 - t.burnout)) / 3.0 for t in translators) / len(translators)
        gain = 0.04 * avg_capacity * collective.pedagogical_stock
        friction = 0.03 * collective.workload_pressure
        collective.pedagogical_stock = max(0.0, collective.pedagogical_stock + gain - friction)
        for t in translators:
            t.energy = clamp(t.energy - 0.01)
            t.burnout = clamp(t.burnout + 0.005)

    def classroom_enactment(self, collective: CollectiveState) -> None:
        teachers = collective.active_by_role(Role.TEACHER)
        if not teachers:
            collective.functional_output = 0.0
            return
        avg_quality = sum((t.cultural_capital + t.energy + (1.0 - t.burnout)) / 3.0 for t in teachers) / len(teachers)
        output = (
            0.45 * avg_quality
            + 0.35 * clamp(collective.pedagogical_stock)
            + 0.20 * collective.legitimacy
            - 0.30 * collective.workload_pressure
            - 0.15 * collective.bureaucratic_pressure
        )
        collective.functional_output = max(0.0, output)
        if collective.functional_output > 0.40:
            collective.legitimacy = clamp(collective.legitimacy + 0.005)
        else:
            collective.legitimacy = clamp(collective.legitimacy - 0.01)

    def reproduction_accounting(self, collective: CollectiveState) -> None:
        for teacher in collective.active_teachers():
            overload = 0.02 + 0.04 * collective.workload_pressure + 0.03 * collective.bureaucratic_pressure
            support = 0.01 * collective.legitimacy + 0.01 * teacher.capital_total()
            teacher.energy = clamp(teacher.energy - overload + support)
            teacher.burnout = clamp(teacher.burnout + overload - support)
            teacher.tenure += 1
        collective.budget_resource = max(0.0, collective.budget_resource + 0.01 * collective.functional_output - 0.015 * collective.workload_pressure)

    def apply_minor_frictions(self, collective: CollectiveState) -> None:
        cfg = self.config.minor_frictions
        if self.rng.random() >= cfg.probability:
            return
        collective.bureaucratic_pressure = clamp(collective.bureaucratic_pressure + cfg.paperwork_increase)
        collective.workload_pressure = clamp(collective.workload_pressure + 0.02)
        if self.rng.random() < cfg.conflict_probability:
            collective.legitimacy = clamp(collective.legitimacy - 0.03)
        exits = 0
        for teacher in collective.active_teachers():
            if exits >= cfg.max_monthly_exit:
                break
            if teacher.burnout > 0.85 and self.rng.random() < 0.20:
                teacher.is_active = False
                exits += 1

    def exit_and_recruitment(self, collective: CollectiveState) -> None:
        for teacher in list(collective.active_teachers()):
            teacher.exit_risk = self._compute_exit_risk(teacher, collective)
            if self.rng.random() < teacher.exit_risk:
                teacher.is_active = False
        desired = {
            Role.BROKER: self.config.roles.brokers,
            Role.TRANSLATOR: self.config.roles.translators,
            Role.TEACHER: self.config.roles.teachers,
        }
        for role, target_count in desired.items():
            current_count = len(collective.active_by_role(role))
            for _ in range(max(0, target_count - current_count)):
                if self._attempt_recruitment(role, collective):
                    collective.teachers.append(self._spawn_recruit(collective.collective_id, role))

    def apply_major_shock(self, collective: CollectiveState) -> None:
        shock = self.config.major_shock
        active = collective.active_teachers()
        if not active:
            return
        if shock.type == ShockType.ATTRITION:
            self._remove_share_of_teachers(active, shock.share)
        elif shock.type == ShockType.TARGETED_ROLE_LOSS:
            role = self._parse_target_role(shock.target)
            self._remove_share_of_teachers([t for t in active if t.role == role], shock.share)
        elif shock.type == ShockType.BUDGET_CUT:
            collective.budget_resource = max(0.0, collective.budget_resource * (1.0 - shock.share))
        elif shock.type == ShockType.PRESTIGE_LOSS:
            collective.legitimacy = clamp(collective.legitimacy * (1.0 - shock.share))
        elif shock.type == ShockType.BUREAUCRATIC_SPIKE:
            collective.bureaucratic_pressure = clamp(collective.bureaucratic_pressure + shock.share)
            collective.workload_pressure = clamp(collective.workload_pressure + shock.share / 2)
        elif shock.type == ShockType.REFORM:
            self._remove_share_of_teachers(active, shock.share / 2)
            collective.bureaucratic_pressure = clamp(collective.bureaucratic_pressure + shock.share / 2)
            collective.legitimacy = clamp(collective.legitimacy - shock.share / 3)

    def _attempt_recruitment(self, role: Role, collective: CollectiveState) -> bool:
        base = self.config.recruitment.for_role(role)
        score = (
            0.35 * base
            + 0.25 * self.config.environment.labor_market_quality
            + 0.15 * self.config.environment.profession_status
            + 0.15 * self.config.environment.salary_regime
            + 0.10 * collective.legitimacy
            - 0.20 * self.config.environment.policy_pressure
        )
        return self.rng.random() < clamp(score)

    def _spawn_recruit(self, collective_id: int, role: Role) -> TeacherAgent:
        self._teacher_counter += 1
        return TeacherAgent(
            teacher_id=self._teacher_counter,
            collective_id=collective_id,
            role=role,
            cultural_capital=sample_bounded_normal(self.rng, 0.50, self.config.capitals_init.std),
            symbolic_capital=sample_bounded_normal(self.rng, 0.22, self.config.capitals_init.std),
            institutional_capital=sample_bounded_normal(self.rng, 0.20, self.config.capitals_init.std),
            energy=sample_bounded_normal(self.rng, 0.68, self.config.capitals_init.std),
            burnout=sample_bounded_normal(self.rng, 0.08, self.config.capitals_init.std / 2),
            orientation=sample_bounded_normal(self.rng, self.config.collective_orientation, self.config.capitals_init.std),
            newcomer=True,
        )

    def _compute_exit_risk(self, teacher: TeacherAgent, collective: CollectiveState) -> float:
        z = (
            1.8 * teacher.burnout
            + 1.2 * self.config.environment.policy_pressure
            + 1.0 * collective.workload_pressure
            - 1.0 * teacher.capital_total()
            - 0.4 * collective.legitimacy
            - 0.3 * self.config.environment.salary_regime
        )
        return clamp(sigmoid(z - 1.5))

    def _refresh_collective_state(self, collective: CollectiveState) -> None:
        active = collective.active_teachers()
        if not active:
            collective.aggregate_burnout = 1.0
            collective.newcomer_share = 0.0
            collective.functional_output = 0.0
        else:
            collective.aggregate_burnout = sum(t.burnout for t in active) / len(active)
            collective.newcomer_share = sum(1 for t in active if t.newcomer) / len(active)
        collective.integral_reproduction_capacity = (
            0.35 * collective.pedagogical_stock
            + 0.30 * collective.budget_resource
            + 0.20 * collective.legitimacy
            + 0.15 * collective.functional_output
            - 0.40 * collective.aggregate_burnout
        )
        for role in Role:
            collective.missing_role_ticks[role] = collective.missing_role_ticks[role] + 1 if len(collective.active_by_role(role)) == 0 else 0

    def _check_disruption(self, collective: CollectiveState) -> None:
        thresholds = self.config.thresholds
        grace = self.config.recruitment.grace_period
        resource_failure = collective.integral_reproduction_capacity <= thresholds.phi_min
        output_failure = collective.functional_output <= thresholds.output_min
        burnout_failure = collective.aggregate_burnout >= thresholds.burnout_max
        role_failure = any(v >= grace for v in collective.missing_role_ticks.values())
        if resource_failure or (output_failure and role_failure) or burnout_failure:
            collective.is_active_collective = False
            if collective.disrupted_tick is None:
                collective.disrupted_tick = self.tick
            if resource_failure and role_failure:
                collective.disruption_reason = DisruptionReason.COMBINED
            elif role_failure:
                collective.disruption_reason = DisruptionReason.ROLE_COLLAPSE
            elif burnout_failure:
                collective.disruption_reason = DisruptionReason.BURNOUT_COLLAPSE
            else:
                collective.disruption_reason = DisruptionReason.RESOURCE_FAILURE

    def collect_metrics(self) -> None:
        active_collectives = [c for c in self.collectives if c.is_active_collective]
        active_share = len(active_collectives) / len(self.collectives) if self.collectives else 0.0
        if active_collectives:
            mean_members = sum(len(c.active_teachers()) for c in active_collectives) / len(active_collectives)
            mean_output = sum(c.functional_output for c in active_collectives) / len(active_collectives)
            mean_phi = sum(c.integral_reproduction_capacity for c in active_collectives) / len(active_collectives)
            mean_burnout = sum(c.aggregate_burnout for c in active_collectives) / len(active_collectives)
            mean_newcomer_share = sum(c.newcomer_share for c in active_collectives) / len(active_collectives)
        else:
            mean_members = 0.0
            mean_output = 0.0
            mean_phi = 0.0
            mean_burnout = 0.0
            mean_newcomer_share = 0.0
        self.metrics.append({
            "tick": self.tick,
            "share_active_collectives": active_share,
            "mean_members": mean_members,
            "mean_functional_output": mean_output,
            "mean_integral_reproduction_capacity": mean_phi,
            "mean_burnout": mean_burnout,
            "mean_newcomer_share": mean_newcomer_share,
        })

    def summary(self) -> dict[str, Any]:
        disrupted = [c for c in self.collectives if not c.is_active_collective]
        reason_counts: dict[str, int] = {}
        for collective in disrupted:
            key = str(collective.disruption_reason.value if collective.disruption_reason else "unknown")
            reason_counts[key] = reason_counts.get(key, 0) + 1
        return {
            "ticks_completed": self.tick,
            "n_collectives": len(self.collectives),
            "active_collectives": sum(1 for c in self.collectives if c.is_active_collective),
            "disrupted_collectives": len(disrupted),
            "disruption_reasons": reason_counts,
            "final_metrics": self.metrics[-1] if self.metrics else {},
        }

    def _remove_share_of_teachers(self, pool: list[TeacherAgent], share: float) -> None:
        if not pool:
            return
        n_remove = min(len(pool), int(round(len(pool) * share)))
        for teacher in self.rng.sample(pool, n_remove):
            teacher.is_active = False

    @staticmethod
    def _parse_target_role(target: str) -> Role:
        normalized = target.strip().lower()
        if normalized == Role.BROKER.value:
            return Role.BROKER
        if normalized == Role.TRANSLATOR.value:
            return Role.TRANSLATOR
        return Role.TEACHER
