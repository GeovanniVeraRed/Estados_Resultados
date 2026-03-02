#!/usr/bin/env python3
import argparse
import re
import unicodedata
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


def normalize_text(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.strip().lower()


def to_num(series: pd.Series) -> pd.Series:
    cleaned = (
        series.astype(str)
        .str.replace(" ", "", regex=False)
        .str.replace(",", "", regex=False)
        .replace({"nan": "0", "None": "0", "": "0"})
    )
    return pd.to_numeric(cleaned, errors="coerce").fillna(0)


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
    return pd.DataFrame(rows)


def read_balance_file(path: Path) -> pd.DataFrame:
    try:
        return pd.read_excel(path, engine="xlrd")
    except Exception:
        return parse_text_xls(path)


def load_month_df(
    root: Path, empresa: str, year: int, month: int, balances_dir: str
) -> pd.DataFrame:
    folder = detect_balances_dir(root, balances_dir)
    files = sorted(folder.glob("*.XLS")) + sorted(folder.glob("*.xls"))

    selected = None
    for file in files:
        try:
            y, mname = parse_balance_filename(file, empresa)
        except ValueError:
            continue
        if y == year and MONTHS[mname] == month:
            selected = file
            break

    if not selected:
        raise FileNotFoundError(
            "No se encontro balanza para empresa/anio/mes solicitados."
        )

    df = read_balance_file(selected)
    df = normalize_columns(df)
    df = df[list(EXPECTED_COLUMNS.values())].copy()
    df["Texto explicativo"] = df["Texto explicativo"].astype(str).str.strip()
    for col in [
        "Arrastre de saldos",
        "Debe per.informe",
        "HabPerInf",
        "Saldo acumulado",
    ]:
        df[col] = to_num(df[col])

    df["movimiento"] = df["HabPerInf"] - df["Debe per.informe"]
    df["saldo_inicial"] = df["Arrastre de saldos"]
    df["saldo_final"] = df["Saldo acumulado"]
    df["variacion"] = df["saldo_final"] - df["saldo_inicial"]
    df["desc_norm"] = df["Texto explicativo"].map(normalize_text)
    return df


def sum_abs_by_contains(
    df: pd.DataFrame, keywords: List[str], field: str = "movimiento"
) -> float:
    keys = [normalize_text(k) for k in keywords]
    mask = df["desc_norm"].apply(lambda x: any(k in x for k in keys))
    return float(df.loc[mask, field].abs().sum())


def sum_var_by_contains(df: pd.DataFrame, keywords: List[str]) -> float:
    keys = [normalize_text(k) for k in keywords]
    mask = df["desc_norm"].apply(lambda x: any(k in x for k in keys))
    return float(df.loc[mask, "variacion"].sum())


def build_cashflow(df: pd.DataFrame) -> pd.DataFrame:
    rows: List[Dict[str, object]] = []

    cobros_ing = sum_abs_by_contains(
        df,
        ["colegiaturas", "ingresos por servicios profesionales", "ventas"],
    )
    var_cxc = sum_var_by_contains(df, ["cuentas por cobrar", "clientes"])
    intereses = sum_abs_by_contains(df, ["intereses ganados en inversiones financ"])

    nomina = sum_abs_by_contains(
        df,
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

    seguridad = sum_abs_by_contains(
        df,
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

    pagos_prov_base = sum_abs_by_contains(
        df,
        [
            "servicios profesionales",
            "gastos de produccion",
            "comisiones bancarias",
            "comisiones sobre ventas",
        ],
    )
    var_cxp = sum_var_by_contains(df, ["cuentas por pagar", "proveedores"])

    var_imp_pagar = sum_var_by_contains(df, ["impuestos por pagar"])
    var_imp_favor = sum_var_by_contains(df, ["impuestos a favor"])

    inv_acciones = sum_var_by_contains(df, ["inversiones en acciones"])
    var_capital = sum_var_by_contains(df, ["capital social"])

    efectivo_ini = sum_abs_by_contains(
        df,
        ["caja", "bancos", "inversiones"],
        field="saldo_inicial",
    )
    efectivo_fin = sum_abs_by_contains(
        df,
        ["caja", "bancos", "inversiones"],
        field="saldo_final",
    )

    def add(cat: str, rubro: str, monto: float, justif: str) -> None:
        rows.append(
            {"Categoria": cat, "Rubro": rubro, "Monto": monto, "Justificacion": justif}
        )

    add(
        "1. Operacion",
        "Cobros por colegiaturas y servicios",
        cobros_ing,
        "Ingreso devengado del mes",
    )
    add(
        "1. Operacion",
        "Ajuste variacion Cuentas por Cobrar",
        -var_cxc,
        "Aumento CxC resta efectivo",
    )
    add("1. Operacion", "Intereses cobrados", intereses, "Rendimientos cobrados")
    add("1. Operacion", "Pagos de nomina y asimilados", -nomina, "Salida por nomina")
    add(
        "1. Operacion",
        "Pagos de seguridad social y prestaciones",
        -seguridad,
        "Salida por cargas patronales",
    )
    add(
        "1. Operacion",
        "Pagos a proveedores y otros gastos (base)",
        -pagos_prov_base,
        "Salida operativa",
    )
    add(
        "1. Operacion",
        "Ajuste variacion Cuentas por Pagar",
        var_cxp,
        "Aumento CxP retiene efectivo",
    )
    add(
        "1. Operacion",
        "Ajuste Impuestos por Pagar",
        var_imp_pagar,
        "Pasivo fiscal como fuente temporal",
    )
    add(
        "1. Operacion",
        "Ajuste Impuestos a Favor",
        -var_imp_favor,
        "Activo fiscal como uso de efectivo",
    )

    flujo_operacion = sum(r["Monto"] for r in rows if r["Categoria"] == "1. Operacion")
    add(
        "1. Operacion", "Flujo neto de operacion", flujo_operacion, "Subtotal operacion"
    )

    add(
        "2. Inversion",
        "Inversiones en Acciones",
        -inv_acciones,
        "Aumento del activo de inversion",
    )
    flujo_inversion = sum(r["Monto"] for r in rows if r["Categoria"] == "2. Inversion")
    add(
        "2. Inversion", "Flujo neto de inversion", flujo_inversion, "Subtotal inversion"
    )

    add(
        "3. Financiamiento",
        "Aportaciones de Capital",
        var_capital,
        "Variacion de capital social",
    )
    flujo_fin = sum(r["Monto"] for r in rows if r["Categoria"] == "3. Financiamiento")
    add(
        "3. Financiamiento",
        "Flujo neto de financiamiento",
        flujo_fin,
        "Subtotal financiamiento",
    )

    flujo_total = flujo_operacion + flujo_inversion + flujo_fin
    add("4. Comprobacion", "Flujo neto total del periodo", flujo_total, "Suma de 1+2+3")
    add(
        "4. Comprobacion",
        "Efectivo al inicio del periodo",
        efectivo_ini,
        "Saldo inicial caja/bancos/inversiones",
    )
    add(
        "4. Comprobacion",
        "Efectivo esperado al final",
        efectivo_ini + flujo_total,
        "Inicio + Flujo neto",
    )
    add(
        "4. Comprobacion",
        "Efectivo al final del periodo",
        efectivo_fin,
        "Saldo final caja/bancos/inversiones",
    )
    add(
        "4. Comprobacion",
        "Diferencia de cuadre",
        (efectivo_ini + flujo_total) - efectivo_fin,
        "Debe ser 0 idealmente",
    )

    return pd.DataFrame(rows)


def export_cashflow(df: pd.DataFrame, output: Path, title: str) -> None:
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        df.to_excel(writer, sheet_name="Flujo_Efectivo", index=False, startrow=3)
        wb = writer.book
        ws = writer.sheets["Flujo_Efectivo"]

        title_fmt = wb.add_format({"bold": True, "font_size": 12})
        head_fmt = wb.add_format({"bold": True, "bg_color": "#D9E1F2", "border": 1})
        money_fmt = wb.add_format({"num_format": "#,##0.00"})
        bold_money = wb.add_format(
            {"bold": True, "bg_color": "#F2F2F2", "num_format": "#,##0.00"}
        )

        ws.write(0, 0, title, title_fmt)
        ws.write(1, 0, "Metodo directo - NIF B-2", wb.add_format({"bold": True}))

        for i, col in enumerate(df.columns):
            ws.write(3, i, col, head_fmt)

        ws.set_column(0, 0, 16)
        ws.set_column(1, 1, 46)
        ws.set_column(2, 2, 18, money_fmt)
        ws.set_column(3, 3, 52)
        ws.freeze_panes(4, 0)
        ws.autofilter(3, 0, 3 + len(df), len(df.columns) - 1)

        for ridx, rubro in enumerate(df["Rubro"].astype(str).tolist(), start=4):
            if "Flujo neto" in rubro or "Diferencia de cuadre" in rubro:
                ws.write(ridx, 2, df.iloc[ridx - 4, 2], bold_money)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Genera flujo de efectivo NIF B-2")
    p.add_argument("--root", default=".", help="Ruta base")
    p.add_argument("--empresa", default="FOCOPA", help="Empresa del nombre de archivo")
    p.add_argument("--balances-dir", default="balances", help="Carpeta de balanzas")
    p.add_argument("--anio", type=int, required=True, help="Anio a procesar")
    p.add_argument("--mes", required=True, help="Mes objetivo")
    p.add_argument("--output", default="Flujo_Efectivo.xlsx", help="Archivo de salida")
    return p


def main() -> None:
    args = build_parser().parse_args()
    root = Path(args.root).resolve()
    month = MONTHS[normalize_text(args.mes)]
    df = load_month_df(root, args.empresa, args.anio, month, args.balances_dir)
    flujo = build_cashflow(df)
    title = f"Flujo de Efectivo {args.empresa} - {args.mes.capitalize()} {args.anio}"
    output = root / args.output
    export_cashflow(flujo, output, title)
    print(f"Archivo generado: {output}")


if __name__ == "__main__":
    main()
