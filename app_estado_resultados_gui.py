#!/usr/bin/env python3
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


MONTHS = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Generador P&L - Estado de Resultados")
        self.root.geometry("980x700")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure("Section.TLabelframe.Label", font=("Segoe UI", 10, "bold"))

        self.base_dir = Path(__file__).resolve().parent
        self.script_path = self.base_dir / "generar_estado_resultados.py"
        venv_python = self.base_dir / ".venv" / "bin" / "python"
        self.runner_python = str(
            venv_python if venv_python.exists() else Path(sys.executable)
        )

        self.empresa = tk.StringVar(value="FOCOPA")
        self.anio_actual = tk.StringVar(value="2025")
        self.anio_comparativo = tk.StringVar(value="2024")
        self.mes_objetivo = tk.StringVar(value="julio")

        self.balances_dir_actual = tk.StringVar(
            value=str((self.base_dir / "balances" / "FOCOPA" / "2025").resolve())
        )
        self.balances_dir_comparativo = tk.StringVar(
            value=str((self.base_dir / "balances" / "FOCOPA" / "2024").resolve())
        )
        self.catalog_path = tk.StringVar(
            value=str(
                (self.base_dir / "catalogo" / "catalogo_agrupaciones.json").resolve()
            )
        )
        self.output_dir = tk.StringVar(value=str(self.base_dir.resolve()))

        self.gen_mensual = tk.BooleanVar(value=True)
        self.gen_anual = tk.BooleanVar(value=False)

        self._build_ui()

    def _build_ui(self) -> None:
        main = ttk.Frame(self.root, padding=16)
        main.pack(fill="both", expand=True)

        ttk.Label(
            main, text="Estado de Resultados - Escritorio", style="Header.TLabel"
        ).pack(anchor="w", pady=(0, 12))

        # Parametros
        frame_params = ttk.LabelFrame(
            main, text="Parametros de reporte", style="Section.TLabelframe"
        )
        frame_params.pack(fill="x", pady=6)

        self._labeled_entry(frame_params, "Empresa", self.empresa, 0, 0)
        self._labeled_entry(frame_params, "Año actual", self.anio_actual, 0, 2)
        self._labeled_entry(
            frame_params, "Año comparativo", self.anio_comparativo, 0, 4
        )

        ttk.Label(frame_params, text="Mes objetivo").grid(
            row=1, column=0, sticky="w", padx=8, pady=6
        )
        cmb_month = ttk.Combobox(
            frame_params,
            textvariable=self.mes_objetivo,
            values=MONTHS,
            state="readonly",
            width=20,
        )
        cmb_month.grid(row=1, column=1, sticky="w", padx=8, pady=6)

        chk1 = ttk.Checkbutton(
            frame_params, text="Generar P&L mensual", variable=self.gen_mensual
        )
        chk2 = ttk.Checkbutton(
            frame_params, text="Generar P&L anual (YTD)", variable=self.gen_anual
        )
        chk1.grid(row=1, column=2, columnspan=2, sticky="w", padx=8, pady=6)
        chk2.grid(row=1, column=4, columnspan=2, sticky="w", padx=8, pady=6)

        # Insumos
        frame_inputs = ttk.LabelFrame(
            main, text="Insumos (cargar o elegir ruta)", style="Section.TLabelframe"
        )
        frame_inputs.pack(fill="x", pady=6)

        self._path_row(
            frame_inputs,
            "Ruta balances año actual",
            self.balances_dir_actual,
            row=0,
            pick_dir=True,
        )
        self._path_row(
            frame_inputs,
            "Ruta balances año comparativo",
            self.balances_dir_comparativo,
            row=1,
            pick_dir=True,
        )
        self._path_row(
            frame_inputs,
            "Archivo de catalogo",
            self.catalog_path,
            row=2,
            pick_dir=False,
        )
        self._path_row(
            frame_inputs,
            "Carpeta de salida",
            self.output_dir,
            row=3,
            pick_dir=True,
        )

        tip = (
            "Patron esperado en balances: Balanza <Empresa> <Mes> <Año>.XLS\n"
            "Ejemplo: Balanza Aula 24 Julio 2025.XLS"
        )
        ttk.Label(frame_inputs, text=tip).grid(
            row=4, column=0, columnspan=3, sticky="w", padx=8, pady=(2, 8)
        )

        # Acciones
        frame_actions = ttk.Frame(main)
        frame_actions.pack(fill="x", pady=10)
        self.btn_run = ttk.Button(
            frame_actions, text="Generar reportes", command=self.run_generation
        )
        self.btn_run.pack(side="left")

        ttk.Button(frame_actions, text="Limpiar log", command=self.clear_log).pack(
            side="left", padx=8
        )

        # Log
        frame_log = ttk.LabelFrame(main, text="Ejecucion", style="Section.TLabelframe")
        frame_log.pack(fill="both", expand=True, pady=6)
        self.log = tk.Text(frame_log, height=18, wrap="word")
        self.log.pack(fill="both", expand=True, padx=8, pady=8)

    def _labeled_entry(
        self,
        parent: ttk.LabelFrame,
        label: str,
        var: tk.StringVar,
        row: int,
        col: int,
    ) -> None:
        ttk.Label(parent, text=label).grid(
            row=row, column=col, sticky="w", padx=8, pady=6
        )
        ttk.Entry(parent, textvariable=var, width=22).grid(
            row=row, column=col + 1, sticky="w", padx=8, pady=6
        )

    def _path_row(
        self,
        parent: ttk.LabelFrame,
        label: str,
        var: tk.StringVar,
        row: int,
        pick_dir: bool,
    ) -> None:
        ttk.Label(parent, text=label).grid(
            row=row, column=0, sticky="w", padx=8, pady=6
        )
        ttk.Entry(parent, textvariable=var, width=90).grid(
            row=row, column=1, sticky="we", padx=8, pady=6
        )

        def browse() -> None:
            if pick_dir:
                selected = filedialog.askdirectory(
                    initialdir=var.get() or str(self.base_dir)
                )
            else:
                selected = filedialog.askopenfilename(
                    initialdir=str(self.base_dir),
                    filetypes=[("JSON", "*.json"), ("Todos", "*.*")],
                )
            if selected:
                var.set(selected)

        ttk.Button(parent, text="Examinar", command=browse).grid(
            row=row, column=2, sticky="w", padx=8, pady=6
        )
        parent.grid_columnconfigure(1, weight=1)

    def clear_log(self) -> None:
        self.log.delete("1.0", tk.END)

    def write_log(self, text: str) -> None:
        self.log.insert(tk.END, text + "\n")
        self.log.see(tk.END)
        self.root.update_idletasks()

    def _build_command(self, modo: str, output_name: str) -> list[str]:
        return [
            self.runner_python,
            str(self.script_path),
            "--empresa",
            self.empresa.get().strip(),
            "--anio-actual",
            self.anio_actual.get().strip(),
            "--anio-comparativo",
            self.anio_comparativo.get().strip(),
            "--mes-objetivo",
            self.mes_objetivo.get().strip(),
            "--modo",
            modo,
            "--balances-dir",
            "balances",
            "--balances-dir-actual",
            self.balances_dir_actual.get().strip(),
            "--balances-dir-comparativo",
            self.balances_dir_comparativo.get().strip(),
            "--catalog-path",
            self.catalog_path.get().strip(),
            "--root",
            str(self.base_dir),
            "--output",
            output_name,
        ]

    def run_generation(self) -> None:
        if not self.gen_mensual.get() and not self.gen_anual.get():
            messagebox.showwarning(
                "Validacion", "Selecciona al menos un tipo de reporte."
            )
            return

        empresa_slug = self.empresa.get().strip().replace(" ", "_")
        month_title = self.mes_objetivo.get().strip().capitalize()
        y1 = self.anio_actual.get().strip()
        y0 = self.anio_comparativo.get().strip()
        output_dir = Path(self.output_dir.get().strip())
        output_dir.mkdir(parents=True, exist_ok=True)

        jobs = []
        if self.gen_mensual.get():
            out = (
                output_dir
                / f"Estado_Resultados_{empresa_slug}_{month_title}_{y1}_vs_{y0}_Mensual.xlsx"
            )
            jobs.append(("mensual", out))
        if self.gen_anual.get():
            out = (
                output_dir
                / f"Estado_Resultados_{empresa_slug}_{month_title}_{y1}_vs_{y0}_YTD.xlsx"
            )
            jobs.append(("acumulado", out))

        self.btn_run.configure(state="disabled")
        self.write_log("Iniciando generacion...")

        try:
            for modo, output_file in jobs:
                self.write_log(f"- Ejecutando modo: {modo}")
                cmd = self._build_command(modo=modo, output_name=str(output_file))
                process = subprocess.run(
                    cmd, capture_output=True, text=True, cwd=self.base_dir
                )
                if process.stdout.strip():
                    self.write_log(process.stdout.strip())
                if process.returncode != 0:
                    if process.stderr.strip():
                        self.write_log(process.stderr.strip())
                    raise RuntimeError(f"Fallo en modo {modo}")
                self.write_log(f"OK -> {output_file}")

            messagebox.showinfo("Completado", "Reporte(s) generado(s) correctamente.")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
        finally:
            self.btn_run.configure(state="normal")


def main() -> None:
    root = tk.Tk()
    app = App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
