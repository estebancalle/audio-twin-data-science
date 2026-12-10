"""Descarga de Statistics Sweden (SCB) todos los datos que usa la simulación.

Uso:  python src/fetch_data.py            -> escribe data/scb_snapshot.json
Los resultados del repositorio se calcularon con la instantánea incluida en data/ (descargada en diciembre de 2026).
"""
import json
from pathlib import Path
import requests

BASE = "https://api.scb.se/OV0104/v1/doris/en/ssd/BE/BE0101"
OUT = Path(__file__).resolve().parent.parent / "data" / "scb_snapshot.json"


def q(code, values):
    return {"code": code, "selection": {"filter": "item", "values": values}}


def post(table, query):
    r = requests.post(f"{BASE}/{table}", json={"query": query, "response": {"format": "json"}}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"{table}: HTTP {r.status_code} {r.text[:300]}")
    js = r.json()
    cols = [c["code"] for c in js["columns"] if c["type"] != "c"]
    return [dict(zip(cols, row["key"]), value=row["values"][0]) for row in js["data"]]


data = {}
# Población mensual por región (01 = condado de Estocolmo, 0180 = municipio, 03 = Uppsala), edad y sexo
data["monthly"] = post("BE0101A/BefolkManadCKM", [
    q("Region", ["01", "0180", "03"]), q("Alder", ["23", "24", "25", "26"]),
    q("Kon", ["1", "2"]), q("Tid", ["2025M12", "2026M01", "2026M09"])])
# Población a 31-dic-2025 (para validar la definición de edad de la tabla mensual)
data["yearend_2025"] = post("BE0101A/BefolkningCKM", [
    q("Region", ["01"]), q("Alder", ["24", "25"]), q("Kon", ["1", "2"]), q("Tid", ["2025"])])
# Nacidos en Suecia (09) frente a nacidos fuera (11), 2025, condado de Estocolmo
data["foreign_2025"] = post("BE0101E/InrUtrFodRegAlKonCKM", [
    q("Region", ["01"]), q("Alder", ["24", "25"]), q("Kon", ["1", "2"]), q("Fodelseregion", ["09", "11"])])
# Nacimientos por mes en Suecia, 2000-2002
data["births"] = post("BE0101G/ManadFoddDod", [
    q("Manad", [f"{m:02d}" for m in range(1, 13)]), q("ContentsCode", ["000000NG"]), q("Tid", ["2000", "2001", "2002"])])
# Crecimiento histórico septiembre -> diciembre (migración) de las edades 23-25 en el condado, 2012-2024
months = [f"{y}M{m}" for y in range(2012, 2025) for m in ("09", "12")]
data["hist_sep_dec"] = post("BefolkManad", [q("Region", ["01"]), q("Alder", ["23", "24", "25"]), q("Tid", months)])
data["cur_sep_dec"] = post("BE0101A/BefolkManadCKM", [
    q("Region", ["01"]), q("Alder", ["24"]), q("Kon", ["TotSa"]), q("Tid", ["2025M09", "2025M12"])])

OUT.write_text(json.dumps(data, indent=1))
print("guardado", OUT, {k: len(v) for k, v in data.items()})
