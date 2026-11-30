#!/bin/sh
# aplicar_diffs.sh (I1, R54). Reconstruye correr_60v3.py desde BASE (correr_60v2.py de C0) aplicando los 24 diffs en orden.
# Portable: sh + patch + python3 (sin sha256sum ni sed GNU). Uso: sh aplicar_diffs.sh [carpeta_con_BASE_y_diffs]
set -e
D="${1:-$(cd "$(dirname "$0")" && pwd)}"
SHA_BASE=754b66f4278e3a96070776bb77462d351697f5a8637158a35269ae17b04e36a3
SHA_FINAL=f0d2338a4a74b83df0d92610f6460183aa3d98c1f306922d5320c41573df6b3d
sha() { python3 -c 'import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$1"; }
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp "$D/correr_60v2.py" "$T/correr_60v3.py"
[ "$(sha "$T/correr_60v3.py")" = "$SHA_BASE" ] || { echo "BASE sha distinto: no es el correr_60v2.py de C0"; exit 2; }
for f in diff_0_ok_a diff_F1_verifica_log_banco_sellos_paneles diff_F2_canario_desde_el_log diff_F3_etiqueta_desconocida_nula diff_F4_veredicto_sin_v diff_F5_mas_de_1_sin_datos_nula diff_F6_jueces_repetidos_o_en_numero_incorrecto diff_F7_reintentos_haiku_y_caso_sin_datos diff_F8_extractor_numero_y_unidad diff_R2_H1_numero_gigante_no_revienta diff_R2_H7_H8_calibrar_rutas_y_salida diff_R2_H9_correr_con_mas_de_1_SIN_DATOS_es_NULA diff_R3_N1_horas_minutos_con_numero_gigante diff_R3_N2_calibrar_entrada_ausente_error_limpio diff_R3_N3_puntuar_calibracion_juez_repetido_es_NULA diff_R4_1_mapa_ligado_al_extracto diff_R4_2_veredictos_de_jueces_calibrados diff_R4_3_dictamen_no_escribe_por_symlink diff_R4_4_etiquetas_duplicadas_son_NULA diff_R4_5_controles_con_id_unico diff_R4_6_extraer_sello_faltante_error_limpio diff_R5_1_anclas_externas_mapa_y_clave diff_R5_2_3_veredictos_igual_a_nomina_aprobada_y_tipos diff_R5_4_extraer_sello_sin_claves_error_limpio; do
  patch -s "$T/correr_60v3.py" < "$D/diffs/$f.txt" || { echo "FALLA al aplicar $f"; exit 3; }
  echo "aplicado $f"
done
rm -f "$T"/*.orig "$T"/*.rej
S=$(sha "$T/correr_60v3.py"); echo "sha final: $S"
[ "$S" = "$SHA_FINAL" ] || { echo "sha final NO coincide con $SHA_FINAL"; exit 4; }
cp "$T/correr_60v3.py" "$D/correr_60v3.reconstruido.py"; echo "OK: correr_60v3.reconstruido.py"
