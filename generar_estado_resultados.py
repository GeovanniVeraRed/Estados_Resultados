#!/usr/bin/env python3
import argparse
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd


MONTHS = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}


BASE_GROUPS = [
    "INGRESOS",
    "COSTO FIJO",
    "COSTO VARIABLE",
    "GASTOS",
    "COSTO INTEGRAL DEL FINANCIAMIENTO",
]


INVERT_SIGN_GROUPS = {"COSTO FIJO", "COSTO VARIABLE", "GASTOS"}


def mask_contains(df: pd.DataFrame, keywords: List[str]) -> pd.Series:
    keys = [normalize_text(k) for k in keywords]
    if "_desc_norm" not in df.columns:
        df["_desc_norm"] = df["Texto explicativo"].astype(str).map(normalize_text)
    return df["_desc_norm"].apply(lambda x: any(k in x for k in keys))


def sum_abs_movement(df: pd.DataFrame, keywords: List[str]) -> float:
    mask = mask_contains(df, keywords)
    return float(df.loc[mask, "movimiento"].abs().sum())


def sum_variation_balance(df: pd.DataFrame, keywords: List[str]) -> float:
    mask = mask_contains(df, keywords)
    var = (
        df.loc[mask, "Saldo acumulado"].sum() - df.loc[mask, "Arrastre de saldos"].sum()
    )
    return float(var)


def build_flujo_efectivo(
    df_month: pd.DataFrame, year: int, month_num: int
) -> pd.DataFrame:
    period_id = int(f"{year}{month_num:02d}01")
    out_rows: List[Dict[str, object]] = []

    societies = sorted(set(df_month["Soc."].astype(str).str.strip().tolist()))

    for soc in societies:
        d = df_month[df_month["Soc."].astype(str).str.strip() == soc].copy()

        cobros = sum_abs_movement(
            d, ["colegiaturas", "ingresos por servicios profesionales", "ventas"]
        ) - sum_variation_balance(d, ["cuentas por cobrar", "clientes"])
        intereses = sum_abs_movement(d, ["intereses ganados en inversiones financ"])
        nomina = -sum_abs_movement(
            d,
            [
                "sueldos directos",
                "sueldos indirectos",
                "aguinaldo directos",
                "aguinaldo indirectos",
                "prima vacacional directos",
                "prima vacacional indirectos",
                "honorarios asimilables",
            ],
        )
        seguridad = -sum_abs_movement(
            d,
            [
                "cuotas de seguridad social",
                "aportaciones para el retiro",
                "aportaciones para vivienda",
                "impuestos sobre nomina",
                "fondo de ahorro",
                "prevision social",
                "seguros al personal",
            ],
        )
        pagos_prov = -sum_abs_movement(
            d,
            [
                "servicios profesionales",
                "gastos de produccion",
                "comisiones bancarias",
                "comisiones sobre ventas",
            ],
        ) + sum_variation_balance(d, ["cuentas por pagar", "proveedores"])
        pago_impuestos = sum_variation_balance(
            d, ["impuestos por pagar"]
        ) - sum_variation_balance(d, ["impuestos a favor"])
        inv_acciones = -sum_variation_balance(d, ["inversiones en acciones"])
        aportaciones_capital = sum_variation_balance(d, ["capital social"])

        incremento_neto = (
            cobros
            + intereses
            + nomina
            + seguridad
            + pagos_prov
            + pago_impuestos
            + inv_acciones
            + aportaciones_capital
        )

        efectivo_mask = mask_contains(d, ["caja", "bancos", "inversiones"])
        efectivo_inicio = float(d.loc[efectivo_mask, "Arrastre de saldos"].sum())
        efectivo_final = float(d.loc[efectivo_mask, "Saldo acumulado"].sum())

        rows_soc = [
            (
                "1. Actividades de Operación",
                "Cobros por colegiaturas y servicios",
                cobros,
            ),
            ("1. Actividades de Operación", "Intereses cobrados", intereses),
            ("1. Actividades de Operación", "Pagos de nómina y asimilados", nomina),
            (
                "1. Actividades de Operación",
                "Pagos de seguridad social y prestaciones",
                seguridad,
            ),
            (
                "1. Actividades de Operación",
                "Pagos a proveedores y otros gastos",
                pagos_prov,
            ),
            ("1. Actividades de Operación", "Pago de impuestos", pago_impuestos),
            ("2. Actividades de Inversión", "Inversiones en Acciones", inv_acciones),
            (
                "3. Actividades de Financiamiento",
                "Aportaciones de Capital",
                aportaciones_capital,
            ),
            (
                "4. Resumen de Efectivo",
                "Incremento (Disminución) Neta de Efectivo",
                incremento_neto,
            ),
            (
                "4. Resumen de Efectivo",
                "(+) Efectivo al inicio del periodo",
                efectivo_inicio,
            ),
            (
                "4. Resumen de Efectivo",
                "(=) Efectivo al final del periodo",
                efectivo_final,
            ),
        ]

        for categoria, rubro, monto in rows_soc:
            out_rows.append(
                {
                    "Fecha": period_id,
                    "Sociedad": soc,
                    "Categoría": categoria,
                    "Rubro": rubro,
                    "Monto": float(monto),
                }
            )

    return pd.DataFrame(out_rows)


DISPLAY_GROUP = {
    "INGRESOS": "INGRESOS",
    "COSTO FIJO": "COSTO FIJO",
    "COSTO VARIABLE": "COSTO VARIABLE",
    "GASTOS": "GASTOS",
    "COSTO INTEGRAL DEL FINANCIAMIENTO": "RESULTADO INTEGRAL DE FINANCIAMIENTO NETO",
}


ROW_LEVEL = {
    "INGRESOS": 1,
    "COSTO FIJO": 2,
    "COSTO VARIABLE": 4,
    "GASTOS": 5,
    "COSTO INTEGRAL DEL FINANCIAMIENTO": 6,
}


EXPECTED_COLUMNS = {
    "soc.": "Soc.",
    "cta.mayor": "Cta.mayor",
    "texto explicativo": "Texto explicativo",
    "mon": "Mon",
    "arrastre de saldos": "Arrastre de saldos",
    "debe per.informe": "Debe per.informe",
    "habperinf": "HabPerInf",
    "saldo acumulado": "Saldo acumulado",
}


@dataclass
class PeriodData:
    month: int
    month_name: str
    year: int
    df: pd.DataFrame


def normalize_text(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.strip().lower()


def to_num(series: pd.Series) -> pd.Series:
    if series.dtype in ("float64", "int64"):
        return series.fillna(0)
    cleaned = (
        series.astype(str)
        .str.replace(" ", "", regex=False)
        .str.replace(",", "", regex=False)
        .replace({"nan": "0", "None": "0", "": "0"})
    )
    return pd.to_numeric(cleaned, errors="coerce").fillna(0)


def safe_pct(num: float, den: float) -> float:
    if den == 0:
        return 0.0
    return num / den


def safe_var_pct(curr: float, prev: float) -> float:
    if prev == 0:
        return 0.0
    return (curr - prev) / prev


def normalize_key(value: str) -> str:
    return normalize_text(str(value)).replace("_", " ").strip()


def detect_balances_dir(root: Path, provided: str) -> Path:
    candidate = root / provided
    if candidate.exists():
        return candidate
    for name in ("balances", "Balances"):
        p = root / name
        if p.exists():
            return p
    raise FileNotFoundError(
        "No se encontro carpeta de balances (balances/ o Balances/)."
    )


def resolve_path(root: Path, value: str) -> Path:
    p = Path(value)
    if not p.is_absolute():
        p = root / p
    return p.resolve()


def resolve_year_balances_dir(
    root: Path,
    explicit_dir: str,
    empresa: str,
    year: int,
    legacy_balances_dir: str,
) -> Path:
    if explicit_dir:
        p = resolve_path(root, explicit_dir)
        if not p.exists():
            raise FileNotFoundError(f"No existe carpeta de balances: {p}")
        return p

    candidates = [
        root / "balances" / empresa / str(year),
        root / "Balances" / empresa / str(year),
        root / "balances" / str(year),
        root / "Balances" / str(year),
    ]
    for c in candidates:
        if c.exists():
            return c

    # Compatibilidad hacia atras: carpeta plana con ambos anios.
    return detect_balances_dir(root, legacy_balances_dir)


def load_catalog(path: Path) -> Dict[str, str]:
    with path.open(encoding="utf-8") as f:
        rows = json.load(f)

    catalog_map: Dict[str, str] = {}
    for row in rows:
        if row.get("num_arreglo") != 1:
            continue
        acct = row.get("cuenta")
        group = row.get("grupototal")
        if acct and group:
            catalog_map[str(acct).strip()] = str(group).strip().upper()
    return catalog_map


def parse_balance_filename(path: Path, empresa: str) -> Tuple[int, str]:
    empresa_norm = normalize_text(empresa)
    name_norm = normalize_text(path.name)
    pattern = rf"^balanza\s+{re.escape(empresa_norm)}\s+(.+?)\s+(\d{{4}})\.xls$"
    match = re.search(pattern, name_norm, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Nombre de archivo invalido para balanza: {path.name}")
    month_raw = normalize_text(match.group(1))
    year = int(match.group(2))
    if month_raw not in MONTHS:
        raise ValueError(f"Mes no reconocido en archivo: {path.name}")
    return year, month_raw


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    rename_map = {}
    for col in df.columns:
        key = normalize_text(col)
        if key in EXPECTED_COLUMNS:
            rename_map[col] = EXPECTED_COLUMNS[key]
    df = df.rename(columns=rename_map)
    missing = [v for v in EXPECTED_COLUMNS.values() if v not in df.columns]
    if missing:
        raise ValueError(f"Columnas faltantes en balanza: {missing}")
    return df


def parse_text_xls(path: Path) -> pd.DataFrame:
    text = path.read_text(encoding="utf-16")
    lines = text.splitlines()

    header_idx = -1
    for i, line in enumerate(lines):
        norm = normalize_text(line)
        if "soc." in norm and "cta.mayor" in norm and "habperinf" in norm:
            header_idx = i
            break

    if header_idx < 0:
        raise ValueError(f"No se encontro encabezado tabular en archivo: {path.name}")

    rows = []
    for line in lines[header_idx + 1 :]:
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split("\t") if p.strip()]
        if len(parts) < 8:
            continue
        if not re.fullmatch(r"\d+", parts[0]):
            continue
        rows.append(
            {
                "Soc.": parts[0],
                "Cta.mayor": parts[1],
                "Texto explicativo": parts[2],
                "Mon": parts[3],
                "Arrastre de saldos": parts[4],
                "Debe per.informe": parts[5],
                "HabPerInf": parts[6],
                "Saldo acumulado": parts[7],
            }
        )

    if not rows:
        raise ValueError(f"No se encontraron filas de datos en archivo: {path.name}")

    return pd.DataFrame(rows)


def read_balance_file(path: Path) -> pd.DataFrame:
    try:
        return pd.read_excel(path, engine="xlrd")
    except Exception:
        return parse_text_xls(path)


def load_year_monthly_balances(
    folder: Path, year: int, target_month: int, empresa: str
) -> List[PeriodData]:
    files = sorted(folder.glob("*.XLS")) + sorted(folder.glob("*.xls"))
    selected: List[Tuple[int, str, Path]] = []
    for file in files:
        try:
            y, month_name = parse_balance_filename(file, empresa)
        except ValueError:
            continue
        month_num = MONTHS[month_name]
        if y == year and month_num <= target_month:
            selected.append((month_num, month_name, file))

    if not selected:
        raise FileNotFoundError(
            f"No se encontraron balanzas para la empresa '{empresa}' en el anio {year} hasta mes {target_month}."
        )

    # Evita duplicar meses por archivos repetidos (ej. dos Julios en la misma carpeta).
    # Si hay varios archivos del mismo mes, se toma el mas reciente por fecha de modificacion.
    by_month: Dict[int, Tuple[str, Path]] = {}
    for month_num, month_name, file in selected:
        if month_num not in by_month:
            by_month[month_num] = (month_name, file)
            continue
        prev_file = by_month[month_num][1]
        if file.stat().st_mtime >= prev_file.stat().st_mtime:
            by_month[month_num] = (month_name, file)
            print(
                f"[WARN] Mes duplicado {month_name}-{year}. Se usa el archivo mas reciente: {file.name}"
            )

    selected = sorted(
        [(m, v[0], v[1]) for m, v in by_month.items()],
        key=lambda x: x[0],
    )
    result: List[PeriodData] = []
    for month_num, month_name, file in selected:
        df = read_balance_file(file)
        df = normalize_columns(df)
        df = df[list(EXPECTED_COLUMNS.values())].copy()
        df["Soc."] = df["Soc."].astype(str).str.strip()
        df["Cta.mayor"] = df["Cta.mayor"].astype(str).str.strip()
        df["Texto explicativo"] = df["Texto explicativo"].astype(str).str.strip()
        df["Mon"] = df["Mon"].astype(str).str.strip()
        for col in [
            "Arrastre de saldos",
            "Debe per.informe",
            "HabPerInf",
            "Saldo acumulado",
        ]:
            df[col] = to_num(df[col])

        key_cols = ["Soc.", "Cta.mayor", "Texto explicativo", "Mon"]
        before = len(df)
        df = df.drop_duplicates(subset=key_cols, keep="last").reset_index(drop=True)
        removed = before - len(df)
        if removed > 0:
            print(
                f"[WARN] {file.name}: se eliminaron {removed} filas duplicadas por llave contable."
            )

        result.append(
            PeriodData(month=month_num, month_name=month_name, year=year, df=df)
        )
    return result


def compute_rolling_saldo(periods: List[PeriodData]) -> pd.DataFrame:
    key_cols = ["Soc.", "Cta.mayor", "Texto explicativo", "Mon"]
    prev_balance: Dict[Tuple[str, str, str, str], float] = {}
    output_parts: List[pd.DataFrame] = []

    for idx, period in enumerate(sorted(periods, key=lambda p: p.month)):
        df = period.df.copy()
        df["movimiento"] = df["HabPerInf"] - df["Debe per.informe"]

        if idx == 0:
            df["saldo_arrastre_usado"] = df["Arrastre de saldos"]
            df["saldo_final"] = df["saldo_arrastre_usado"] + df["movimiento"]
        else:
            arrastres = []
            for _, row in df.iterrows():
                key = (
                    row["Soc."],
                    row["Cta.mayor"],
                    row["Texto explicativo"],
                    row["Mon"],
                )
                arr = prev_balance.get(key)
                if arr is None:
                    arr = row["Arrastre de saldos"]
                arrastres.append(arr)
            df["saldo_arrastre_usado"] = arrastres
            df["saldo_final"] = df["saldo_arrastre_usado"] + df["movimiento"]

        for _, row in df.iterrows():
            key = (row["Soc."], row["Cta.mayor"], row["Texto explicativo"], row["Mon"])
            prev_balance[key] = float(row["saldo_final"])

        df["anio"] = period.year
        df["mes_num"] = period.month
        df["mes_nombre"] = period.month_name
        output_parts.append(df)

    return pd.concat(output_parts, ignore_index=True)


def map_accounts(df: pd.DataFrame, catalog_map: Dict[str, str]) -> pd.DataFrame:
    mapped = df.copy()
    mapped["grupototal"] = mapped["Cta.mayor"].map(catalog_map)
    mapped["mapeado"] = mapped["grupototal"].notna()
    return mapped


def load_balance_etl_catalog(
    path: Path,
) -> Tuple[Dict[Tuple[str, str], str], Dict[str, str]]:
    with path.open(encoding="utf-8") as f:
        rows = json.load(f)

    by_account_desc: Dict[Tuple[str, str], str] = {}
    fallback_candidates: Dict[str, set] = {}

    for row in rows:
        account = str(row.get("Cuenta", "")).strip()
        grouping = str(row.get("Agrupacion", "")).strip()
        name = str(row.get("NombreCuenta", "")).strip()
        if not account or not grouping:
            continue

        grouping_clean = grouping
        fallback_candidates.setdefault(account, set()).add(grouping_clean)
        if name:
            by_account_desc[(account, normalize_key(name))] = grouping_clean

    by_account_unique: Dict[str, str] = {}
    for account, groups in fallback_candidates.items():
        if len(groups) == 1:
            by_account_unique[account] = list(groups)[0]

    return by_account_desc, by_account_unique


def apply_balance_etl_map(
    df: pd.DataFrame,
    by_account_desc: Dict[Tuple[str, str], str],
    by_account_unique: Dict[str, str],
) -> pd.DataFrame:
    mapped = df.copy()
    mapped["balance_desc_norm"] = (
        mapped["Texto explicativo"].astype(str).map(normalize_key)
    )

    def resolve_group(row: pd.Series) -> str:
        account = str(row["Cta.mayor"]).strip()
        desc_norm = row["balance_desc_norm"]
        by_desc = by_account_desc.get((account, desc_norm))
        if by_desc:
            return by_desc
        return by_account_unique.get(account, "")

    mapped["balance_grupo_etl"] = mapped.apply(resolve_group, axis=1)
    mapped["balance_mapeado"] = mapped["balance_grupo_etl"].astype(str).str.len() > 0
    return mapped


def load_balance_config(path: Path) -> Dict[str, Dict[str, object]]:
    with path.open(encoding="utf-8") as f:
        rows = json.load(f)

    definitions: Dict[str, Dict[str, object]] = {}

    for idx, row in enumerate(rows):
        if normalize_key(row.get("NOMBREREPORTE", "")) != "balancegeneral":
            continue

        label = str(row.get("ETIQUETACAMPO") or row.get("SECCION") or "").strip()
        if not label:
            continue

        num_arr = int(row.get("NUM_ARREGLO", 1))
        source = str(row.get("CLAVE_CUENTA") or label).strip()
        parent = str(row.get("GRUPOTOTAL") or "").strip()
        sign = -1 if str(row.get("TIPOAFECTACION", "+")).strip() == "-" else 1

        definitions[label] = {
            "label": label,
            "num_arr": num_arr,
            "source": source,
            "parent": parent,
            "sign": sign,
            "order": idx,
            "source_norm": normalize_key(source),
        }

    if "TOTAL PASIVO" not in definitions:
        definitions["TOTAL PASIVO"] = {
            "label": "TOTAL PASIVO",
            "num_arr": 2,
            "source": "TOTAL PASIVO",
            "parent": "TOTAL DE PASIVO Y CAPITAL",
            "sign": 1,
            "order": max((v["order"] for v in definitions.values()), default=0) + 1,
            "source_norm": normalize_key("TOTAL PASIVO"),
        }

    for lbl in ("TOTAL PASIVO A CORTO PLAZO", "TOTAL PASIVO A LARGO PLAZO"):
        if lbl in definitions:
            definitions[lbl]["parent"] = "TOTAL PASIVO"
            definitions[lbl]["sign"] = 1

    return definitions


def build_balance_report(
    curr_target: pd.DataFrame,
    prev_target: pd.DataFrame,
    curr_label: str,
    prev_label: str,
    etl_catalog_path: Path,
    balance_config_path: Path,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    by_account_desc, by_account_unique = load_balance_etl_catalog(etl_catalog_path)
    curr_balance = apply_balance_etl_map(
        curr_target, by_account_desc, by_account_unique
    )
    prev_balance = apply_balance_etl_map(
        prev_target, by_account_desc, by_account_unique
    )

    # Alineado con semantica mensual de plataforma (saldomes):
    # para Balance comparativo mensual se usa el negativo del movimiento.
    curr_balance["balance_valor"] = -curr_balance["movimiento"]
    prev_balance["balance_valor"] = -prev_balance["movimiento"]

    cfg = load_balance_config(balance_config_path)

    with balance_config_path.open(encoding="utf-8") as f:
        cfg_rows = json.load(f)
    label_multiplier: Dict[str, int] = {}
    for row in cfg_rows:
        if normalize_key(row.get("NOMBREREPORTE", "")) != "balancegeneral":
            continue
        if int(row.get("NUM_ARREGLO", 1)) != 1:
            continue
        label = str(row.get("ETIQUETACAMPO") or row.get("SECCION") or "").strip()
        if not label:
            continue
        label_multiplier[label] = label_multiplier.get(label, 0) + 1

    curr_by_group = (
        curr_balance[curr_balance["balance_mapeado"]]
        .groupby("balance_grupo_etl", as_index=False)["balance_valor"]
        .sum()
    )
    prev_by_group = (
        prev_balance[prev_balance["balance_mapeado"]]
        .groupby("balance_grupo_etl", as_index=False)["balance_valor"]
        .sum()
    )

    curr_map = {
        normalize_key(r["balance_grupo_etl"]): float(r["balance_valor"])
        for _, r in curr_by_group.iterrows()
    }
    prev_map = {
        normalize_key(r["balance_grupo_etl"]): float(r["balance_valor"])
        for _, r in prev_by_group.iterrows()
    }

    children: Dict[str, List[str]] = {}
    for label, meta in list(cfg.items()):
        parent = str(meta["parent"]).strip()
        if parent:
            children.setdefault(parent, []).append(label)
            if parent not in cfg:
                cfg[parent] = {
                    "label": parent,
                    "num_arr": 2,
                    "source": parent,
                    "parent": "",
                    "sign": 1,
                    "order": meta["order"] + 1000,
                    "source_norm": normalize_key(parent),
                }

    for key in children:
        children[key] = sorted(children[key], key=lambda x: int(cfg[x]["order"]))

    values_curr: Dict[str, float] = {}
    values_prev: Dict[str, float] = {}

    def compute_value(label: str) -> Tuple[float, float]:
        if label in values_curr:
            return values_curr[label], values_prev[label]

        meta = cfg[label]
        if int(meta["num_arr"]) == 1:
            src_norm = meta["source_norm"]
            cval = curr_map.get(src_norm, 0.0)
            pval = prev_map.get(src_norm, 0.0)
        else:
            cval = 0.0
            pval = 0.0
            for child in children.get(label, []):
                child_c, child_p = compute_value(child)
                child_sign = int(cfg[child]["sign"])
                cval += child_c * child_sign
                pval += child_p * child_sign

        values_curr[label] = float(cval)
        values_prev[label] = float(pval)
        return values_curr[label], values_prev[label]

    for label in sorted(cfg.keys(), key=lambda x: int(cfg[x]["order"])):
        compute_value(label)

    preferred_sequence = [
        "TOTAL ACTIVO",
        "TOTAL PASIVO A CORTO PLAZO",
        "TOTAL PASIVO A LARGO PLAZO",
        "TOTAL CAPITAL ",
        "TOTAL PASIVO",
        "TOTAL DE PASIVO Y CAPITAL",
    ]

    ordered_labels: List[str] = []
    seen: set = set()

    def append_node(label: str) -> None:
        if label in seen or label not in cfg:
            return
        if label in children:
            for child in children[label]:
                append_node(child)
        seen.add(label)
        ordered_labels.append(label)

    for top in preferred_sequence:
        append_node(top)

    for label in sorted(cfg.keys(), key=lambda x: int(cfg[x]["order"])):
        append_node(label)

    def format_balance_pct(diff: float, prev: float):
        if prev == 0:
            return "-"
        return diff / prev

    rows = []
    keep_zero_labels = {
        "Caja, Bancos e Inversiones",
        "Cuentas por Cobrar",
        "Impuestos a Favor",
        "Depreciacion Acumulada",
        "Inversiones en Acciones",
        "Cuentas por Pagar",
        "Impuestos por Pagar",
        "Capital Social",
        "Resultado de Ejercicios Anteriores",
        "TOTAL ACTIVO CIRCULANTE",
        "TOTAL ACTIVO FIJO",
        "TOTAL ACTIVO",
        "TOTAL PASIVO A CORTO PLAZO",
        "TOTAL PASIVO",
        "TOTAL CAPITAL ",
        "TOTAL DE PASIVO Y CAPITAL",
    }
    for label in ordered_labels:
        cval = values_curr.get(label, 0.0)
        pval = values_prev.get(label, 0.0)
        display_mult = (
            label_multiplier.get(label, 1)
            if int(cfg.get(label, {}).get("num_arr", 2)) == 1
            else 1
        )
        cshow = cval * display_mult
        pshow = pval * display_mult
        if cshow == 0 and pshow == 0 and label not in keep_zero_labels:
            continue

        diff = cshow - pshow
        rows.append(
            {
                "Cuenta": label,
                curr_label: cshow,
                prev_label: pshow,
                "Diferencia": diff,
                "%": format_balance_pct(diff, pshow),
            }
        )

    balance_df = pd.DataFrame(rows)
    no_map = curr_balance[~curr_balance["balance_mapeado"]].copy()
    return balance_df, no_map


def build_concept_totals(df_month: pd.DataFrame) -> Dict[str, float]:
    totals = {
        group: float(
            df_month.loc[df_month["grupototal"] == group, "valor_reporte"].sum()
        )
        for group in BASE_GROUPS
    }
    ingresos = totals["INGRESOS"]
    costo_fijo = totals["COSTO FIJO"]
    costo_var = totals["COSTO VARIABLE"]
    gastos = totals["GASTOS"]
    cif = totals["COSTO INTEGRAL DEL FINANCIAMIENTO"]

    totals["COSTO TOTAL"] = costo_fijo + costo_var
    totals["MARGEN BRUTO"] = ingresos - totals["COSTO TOTAL"]
    totals["UTILIDAD OPERATIVA"] = totals["MARGEN BRUTO"] - gastos
    totals["EBIT"] = totals["UTILIDAD OPERATIVA"] + cif
    return totals


def build_detallado(
    current_df: pd.DataFrame,
    prev_df: pd.DataFrame,
    current_label: str,
    prev_label: str,
) -> pd.DataFrame:
    curr = (
        current_df.groupby(
            ["Soc.", "Cta.mayor", "Texto explicativo", "grupototal"], as_index=False
        )["valor_reporte"]
        .sum()
        .rename(columns={"valor_reporte": current_label})
    )
    prev = (
        prev_df.groupby(
            ["Soc.", "Cta.mayor", "Texto explicativo", "grupototal"], as_index=False
        )["valor_reporte"]
        .sum()
        .rename(columns={"valor_reporte": prev_label})
    )
    merged = curr.merge(
        prev, on=["Soc.", "Cta.mayor", "Texto explicativo", "grupototal"], how="outer"
    ).fillna(0)

    current_ing = float(
        merged.loc[merged["grupototal"] == "INGRESOS", current_label].sum()
    )
    prev_ing = float(merged.loc[merged["grupototal"] == "INGRESOS", prev_label].sum())

    rows = []
    ordered_groups = [
        "INGRESOS",
        "COSTO FIJO",
        "COSTO VARIABLE",
        "GASTOS",
        "COSTO INTEGRAL DEL FINANCIAMIENTO",
    ]

    for group in ordered_groups:
        detail = merged.loc[merged["grupototal"] == group].copy()
        detail = detail.sort_values(by=["Soc.", "Cta.mayor", "Texto explicativo"])
        subtotal_curr = float(detail[current_label].sum())
        subtotal_prev = float(detail[prev_label].sum())

        for _, r in detail.iterrows():
            curr_val = float(r[current_label])
            prev_val = float(r[prev_label])
            rows.append(
                {
                    "Nivel": ROW_LEVEL[group],
                    "Soc.": r["Soc."],
                    "Cuenta": r["Cta.mayor"],
                    "Descripcion": r["Texto explicativo"],
                    current_label: curr_val,
                    "%_" + current_label: safe_pct(curr_val, current_ing),
                    prev_label: prev_val,
                    "%_" + prev_label: safe_pct(prev_val, prev_ing),
                    "Diferencia": curr_val - prev_val,
                    "%_Variacion": safe_var_pct(curr_val, prev_val),
                    "%Partida": safe_pct(curr_val, subtotal_curr),
                    "_sort": (ROW_LEVEL[group], 1, r["Cta.mayor"]),
                }
            )

        rows.append(
            {
                "Nivel": "",
                "Soc.": "",
                "Cuenta": "",
                "Descripcion": DISPLAY_GROUP[group],
                current_label: subtotal_curr,
                "%_" + current_label: safe_pct(subtotal_curr, current_ing),
                prev_label: subtotal_prev,
                "%_" + prev_label: safe_pct(subtotal_prev, prev_ing),
                "Diferencia": subtotal_curr - subtotal_prev,
                "%_Variacion": safe_var_pct(subtotal_curr, subtotal_prev),
                "%Partida": 1.0,
                "_sort": (ROW_LEVEL[group], 2, DISPLAY_GROUP[group]),
            }
        )

    # Totales de resultado
    totals_curr = build_concept_totals(current_df)
    totals_prev = build_concept_totals(prev_df)

    derived_rows = [
        ("COSTO TOTAL", 4),
        ("UTILIDAD BRUTA", 4),
        ("RESULTADO OPERATIVO", 5),
        ("RESULTADO INTEGRAL DE FINANCIAMIENTO NETO", 6),
        ("RESULTADO EBIT", 6),
    ]

    map_total_key = {
        "COSTO TOTAL": "COSTO TOTAL",
        "UTILIDAD BRUTA": "MARGEN BRUTO",
        "RESULTADO OPERATIVO": "UTILIDAD OPERATIVA",
        "RESULTADO INTEGRAL DE FINANCIAMIENTO NETO": "COSTO INTEGRAL DEL FINANCIAMIENTO",
        "RESULTADO EBIT": "EBIT",
    }

    for label, lvl in derived_rows:
        k = map_total_key[label]
        cval = totals_curr[k]
        pval = totals_prev[k]
        rows.append(
            {
                "Nivel": "",
                "Soc.": "",
                "Cuenta": "",
                "Descripcion": label,
                current_label: cval,
                "%_" + current_label: safe_pct(cval, current_ing),
                prev_label: pval,
                "%_" + prev_label: safe_pct(pval, prev_ing),
                "Diferencia": cval - pval,
                "%_Variacion": safe_var_pct(cval, pval),
                "%Partida": "",
                "_sort": (lvl, 3, label),
            }
        )

    out = (
        pd.DataFrame(rows)
        .sort_values("_sort")
        .drop(columns=["_sort"])
        .reset_index(drop=True)
    )
    return out


def build_resumen(
    current_df: pd.DataFrame, prev_df: pd.DataFrame, current_label: str, prev_label: str
) -> pd.DataFrame:
    c = build_concept_totals(current_df)
    p = build_concept_totals(prev_df)

    concepts = [
        ("Ingresos", "INGRESOS"),
        ("Costo Fijo", "COSTO FIJO"),
        ("Costo Variable", "COSTO VARIABLE"),
        ("Costo Total", "COSTO TOTAL"),
        ("Margen Bruto", "MARGEN BRUTO"),
        ("Gastos", "GASTOS"),
        ("Total Costo y Gastos", "TOTAL_COSTO_Y_GASTOS"),
        ("Utilidad Operativa", "UTILIDAD OPERATIVA"),
        ("Costo integral de financiamiento", "COSTO INTEGRAL DEL FINANCIAMIENTO"),
        ("EBIT", "EBIT"),
    ]

    rows = []
    c_ing = c["INGRESOS"]
    p_ing = p["INGRESOS"]
    for label, key in concepts:
        if key == "TOTAL_COSTO_Y_GASTOS":
            cval = c["COSTO TOTAL"] + c["GASTOS"]
            pval = p["COSTO TOTAL"] + p["GASTOS"]
        else:
            cval = c[key]
            pval = p[key]
        rows.append(
            {
                "Concepto": label,
                current_label: cval,
                "%_" + current_label: safe_pct(cval, c_ing),
                prev_label: pval,
                "%_" + prev_label: safe_pct(pval, p_ing),
                "Diferencia": cval - pval,
                "%_Variacion": safe_var_pct(cval, pval),
            }
        )

    return pd.DataFrame(rows)


def format_sheet(
    writer: pd.ExcelWriter,
    sheet_name: str,
    df: pd.DataFrame,
    header_row: int = 0,
) -> None:
    workbook = writer.book
    worksheet = writer.sheets[sheet_name]
    money_fmt = workbook.add_format({"num_format": "#,##0.00"})
    pct_fmt = workbook.add_format({"num_format": "0.0%"})
    header_fmt = workbook.add_format(
        {"bold": True, "bg_color": "#D9E1F2", "border": 1, "align": "center"}
    )
    total_row_fmt = workbook.add_format(
        {"bold": True, "bg_color": "#F2F2F2", "num_format": "#,##0.00"}
    )
    total_row_pct_fmt = workbook.add_format(
        {"bold": True, "bg_color": "#F2F2F2", "num_format": "0.0%"}
    )
    total_row_text_fmt = workbook.add_format({"bold": True, "bg_color": "#F2F2F2"})

    for idx, col in enumerate(df.columns):
        width = max(12, min(52, len(str(col)) + 4))
        worksheet.set_column(idx, idx, width)
        if col.startswith("%"):
            worksheet.set_column(idx, idx, width, pct_fmt)
        elif pd.api.types.is_numeric_dtype(df[col]):
            worksheet.set_column(idx, idx, width, money_fmt)

    for idx, col in enumerate(df.columns):
        worksheet.write(header_row, idx, col, header_fmt)

    worksheet.freeze_panes(header_row + 1, 0)
    worksheet.autofilter(header_row, 0, header_row + len(df), len(df.columns) - 1)

    highlight_labels = {
        "INGRESOS",
        "COSTO FIJO",
        "COSTO VARIABLE",
        "GASTOS",
        "RESULTADO INTEGRAL DE FINANCIAMIENTO NETO",
        "COSTO TOTAL",
        "UTILIDAD BRUTA",
        "RESULTADO OPERATIVO",
        "RESULTADO EBIT",
        "Ingresos",
        "Costo Fijo",
        "Costo Variable",
        "Costo Total",
        "Margen Bruto",
        "Gastos",
        "Total Costo y Gastos",
        "Utilidad Operativa",
        "Costo integral de financiamiento",
        "EBIT",
        "TOTAL ACTIVO CIRCULANTE",
        "TOTAL ACTIVO FIJO",
        "TOTAL OTROS ACTIVOS",
        "TOTAL ACTIVO",
        "TOTAL PASIVO A CORTO PLAZO",
        "TOTAL PASIVO A LARGO PLAZO",
        "TOTAL PASIVO",
        "TOTAL CAPITAL",
        "TOTAL CAPITAL ",
        "TOTAL DE PASIVO Y CAPITAL",
    }

    label_col = None
    for col_name in ("Descripcion", "Concepto", "Cuenta"):
        if col_name in df.columns:
            label_col = df.columns.get_loc(col_name)
            break

    if label_col is not None:
        for i, val in enumerate(
            df.iloc[:, label_col].astype(str).tolist(), start=header_row + 1
        ):
            if val in highlight_labels:
                for j, col in enumerate(df.columns):
                    if col.startswith("%"):
                        worksheet.write(
                            i, j, df.iloc[i - header_row - 1, j], total_row_pct_fmt
                        )
                    elif col in (
                        "Nivel",
                        "Soc.",
                        "Cuenta",
                        "Descripcion",
                        "Concepto",
                        "Cta.mayor",
                        "Texto explicativo",
                        "Mon",
                        "mes_nombre",
                    ):
                        worksheet.write(
                            i, j, df.iloc[i - header_row - 1, j], total_row_text_fmt
                        )
                    else:
                        worksheet.write(
                            i, j, df.iloc[i - header_row - 1, j], total_row_fmt
                        )


def run(args: argparse.Namespace) -> Path:
    root = Path(args.root).resolve()
    catalog_path = root / args.catalog_path

    if not catalog_path.exists():
        raise FileNotFoundError(f"No existe catalogo: {catalog_path}")

    balance_etl_path = root / args.balance_etl_path
    balance_config_path = root / args.balance_config_path
    if not balance_etl_path.exists():
        raise FileNotFoundError(f"No existe catalogo etl_cuenta: {balance_etl_path}")
    if not balance_config_path.exists():
        raise FileNotFoundError(
            f"No existe segunda configuracion de balance: {balance_config_path}"
        )

    catalog_map = load_catalog(catalog_path)
    target_month = MONTHS[normalize_text(args.mes_objetivo)]

    balances_dir_actual = resolve_year_balances_dir(
        root,
        args.balances_dir_actual,
        args.empresa,
        args.anio_actual,
        args.balances_dir,
    )
    balances_dir_comparativo = resolve_year_balances_dir(
        root,
        args.balances_dir_comparativo,
        args.empresa,
        args.anio_comparativo,
        args.balances_dir,
    )

    curr_periods = load_year_monthly_balances(
        balances_dir_actual, args.anio_actual, target_month, args.empresa
    )
    prev_periods = load_year_monthly_balances(
        balances_dir_comparativo, args.anio_comparativo, target_month, args.empresa
    )

    curr_full = map_accounts(compute_rolling_saldo(curr_periods), catalog_map)
    prev_full = map_accounts(compute_rolling_saldo(prev_periods), catalog_map)

    curr_target = curr_full[curr_full["mes_num"] == target_month].copy()
    prev_target = prev_full[prev_full["mes_num"] == target_month].copy()

    curr_mapped = curr_target[curr_target["mapeado"]].copy()
    prev_mapped = prev_target[prev_target["mapeado"]].copy()

    value_col = "movimiento" if args.modo == "mensual" else "saldo_final"
    curr_mapped["valor_reporte"] = curr_mapped[value_col]
    prev_mapped["valor_reporte"] = prev_mapped[value_col]

    for group in INVERT_SIGN_GROUPS:
        curr_mapped.loc[curr_mapped["grupototal"] == group, "valor_reporte"] *= -1
        prev_mapped.loc[prev_mapped["grupototal"] == group, "valor_reporte"] *= -1

    # Cuentas candidatas a P&L (ingresos/costos/gastos) por prefijo contable.
    # Evita considerar como "no mapeadas" cuentas puramente de balance general.
    curr_target["elegible_pl"] = (
        curr_target["Cta.mayor"].astype(str).str.startswith(("4", "5", "6"))
    )

    # Para auditoria operativa, "No_mapeadas" se limita al periodo actual y solo cuentas P&L.
    # Esto evita mezclar comparativo y evita inflar conteos con cuentas de balance.
    no_mapeadas = curr_target[
        (~curr_target["mapeado"]) & (curr_target["elegible_pl"])
    ].copy()

    mes_display = args.mes_objetivo.capitalize()
    curr_label = f"{mes_display} {args.anio_actual}"
    prev_label = f"{mes_display} {args.anio_comparativo}"

    detallado = build_detallado(curr_mapped, prev_mapped, curr_label, prev_label)
    resumen = build_resumen(curr_mapped, prev_mapped, curr_label, prev_label)
    flujo_efectivo = build_flujo_efectivo(
        curr_target.copy(), args.anio_actual, target_month
    )
    balance_final, no_mapeadas_balance = build_balance_report(
        curr_target,
        prev_target,
        curr_label,
        prev_label,
        balance_etl_path,
        balance_config_path,
    )

    output = root / args.output
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        detallado.to_excel(writer, sheet_name="Detallado", index=False, startrow=4)
        resumen.to_excel(writer, sheet_name="Resumen", index=False, startrow=4)
        flujo_efectivo.to_excel(
            writer, sheet_name="Flujo_Efectivo", index=False, startrow=3
        )

        ws_det = writer.sheets["Detallado"]
        ws_res = writer.sheets["Resumen"]
        ws_fe = writer.sheets["Flujo_Efectivo"]

        sociedad_val = " / ".join(sorted(set(curr_mapped["Soc."].astype(str))))
        title_main = (
            f"{mes_display} {args.anio_actual} Vs {mes_display} {args.anio_comparativo} "
            "P&L (Mx$000)"
        )

        title_fmt = writer.book.add_format({"bold": True, "font_size": 12})
        subtitle_fmt = writer.book.add_format({"bold": True, "font_size": 10})

        ws_det.write(0, 0, args.empresa.upper(), title_fmt)
        ws_det.write(1, 0, f"Sociedad: {sociedad_val}", subtitle_fmt)
        ws_det.write(2, 0, title_main, subtitle_fmt)
        mode_label = "Mensual" if args.modo == "mensual" else "Acumulado (YTD)"
        ws_det.write(3, 0, mode_label, subtitle_fmt)

        ws_res.write(0, 0, title_main, title_fmt)
        ws_res.write(1, 0, mode_label, subtitle_fmt)

        ws_fe.write(
            0,
            0,
            f"Flujo de Efectivo {args.empresa} - {mes_display} {args.anio_actual}",
            title_fmt,
        )
        ws_fe.write(1, 0, "Método directo - NIF B-2", subtitle_fmt)

        nm_cols = [
            "Soc.",
            "Cta.mayor",
            "Texto explicativo",
            "Mon",
            "anio",
            "mes_nombre",
            "Arrastre de saldos",
            "Debe per.informe",
            "HabPerInf",
            "movimiento",
            "saldo_arrastre_usado",
            "saldo_final",
        ]
        no_mapeadas[nm_cols].to_excel(
            writer, sheet_name="No_mapeadas", index=False, startrow=1
        )

        balance_final.to_excel(
            writer, sheet_name="Balance General", index=False, startrow=1
        )

        nmb_cols = [
            "Soc.",
            "Cta.mayor",
            "Texto explicativo",
            "Mon",
            "anio",
            "mes_nombre",
            "Arrastre de saldos",
            "Debe per.informe",
            "HabPerInf",
            "movimiento",
            "saldo_arrastre_usado",
            "saldo_final",
            "balance_grupo_etl",
        ]
        no_mapeadas_balance[nmb_cols].to_excel(
            writer, sheet_name="No_mapeadas_balance", index=False, startrow=1
        )

        ws_nm = writer.sheets["No_mapeadas"]
        ws_nm.write(0, 0, "Cuentas no mapeadas (excluidas del P&L)", title_fmt)

        ws_bg = writer.sheets["Balance General"]
        ws_bg.write(
            0, 0, f"Balance General - {mes_display} {args.anio_actual}", title_fmt
        )

        ws_nmb = writer.sheets["No_mapeadas_balance"]
        ws_nmb.write(
            0,
            0,
            "Cuentas de balance sin mapeo en etl_cuenta (periodo actual)",
            title_fmt,
        )

        format_sheet(writer, "Detallado", detallado, header_row=4)
        format_sheet(writer, "Resumen", resumen, header_row=4)
        format_sheet(writer, "Flujo_Efectivo", flujo_efectivo, header_row=3)
        format_sheet(writer, "No_mapeadas", no_mapeadas[nm_cols], header_row=1)
        format_sheet(writer, "Balance General", balance_final, header_row=1)
        format_sheet(
            writer,
            "No_mapeadas_balance",
            no_mapeadas_balance[nmb_cols],
            header_row=1,
        )

    return output


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Genera Estado de Resultados FOCOPA")
    parser.add_argument(
        "--empresa",
        default="FOCOPA",
        help="Nombre de empresa para detectar archivos (ej: FOCOPA, Aula 24)",
    )
    parser.add_argument("--root", default=".", help="Ruta base del proyecto")
    parser.add_argument(
        "--balances-dir", default="balances", help="Carpeta de balanzas"
    )
    parser.add_argument(
        "--balances-dir-actual",
        default="",
        help="Carpeta de balanzas del anio actual (recomendado, ej: balances/FOCOPA/2025)",
    )
    parser.add_argument(
        "--balances-dir-comparativo",
        default="",
        help="Carpeta de balanzas del anio comparativo (recomendado, ej: balances/FOCOPA/2024)",
    )
    parser.add_argument(
        "--catalog-path",
        default="catalogo/catalogo_agrupaciones.json",
        help="Ruta del catalogo",
    )
    parser.add_argument(
        "--balance-etl-path",
        default="catalogo/etl_cuenta.json",
        help="Ruta del catalogo de agrupacion de balance (etl_cuenta)",
    )
    parser.add_argument(
        "--balance-config-path",
        default="catalogo/segunda_configuracion_balance.json",
        help="Ruta del segundo catalogo de configuracion de balance",
    )
    parser.add_argument(
        "--anio-actual", type=int, required=True, help="Anio actual del reporte"
    )
    parser.add_argument(
        "--anio-comparativo",
        type=int,
        required=True,
        help="Anio comparativo del reporte",
    )
    parser.add_argument(
        "--mes-objetivo", required=True, help="Mes objetivo (ej: julio)"
    )
    parser.add_argument(
        "--modo",
        choices=["mensual", "acumulado"],
        default="mensual",
        help="Modo de calculo: mensual usa movimiento del mes; acumulado usa saldo_final",
    )
    parser.add_argument(
        "--output",
        default="Estado_Resultados_FOCOPA.xlsx",
        help="Nombre de salida del archivo XLSX",
    )
    return parser


if __name__ == "__main__":
    parser = build_parser()
    args = parser.parse_args()
    output_path = run(args)
    print(f"Archivo generado: {output_path}")
