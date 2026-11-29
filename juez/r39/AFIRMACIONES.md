# AFIRMACIONES escalon 50

```json
{
 "archivos": [
  {
   "ruta": "DICTAMEN.json",
   "sha256": "fe92b351482a51915c9e12d48823ee18d81edba185444e8cd5adce7de50dba54"
  },
  {
   "ruta": "juez_gemini_ENTRADA.txt",
   "sha256": "7c3de859215126e1879b8c2d85f94845030d0bf5bc7354bd9a5eedbb03c24e11"
  },
  {
   "ruta": "juez_gemini_SALIDA_cruda.json",
   "sha256": "15617ad4f8625a75dad0f6219b03b59942e7bb4774d13ce9b4c91a8086eb63ff"
  },
  {
   "ruta": "log_graduador_seq0_GENESIS_redactado.json",
   "sha256": "093e8fa8d66c53a94e1c5235ed88d4cb07947438f13132756b201081e6355b41"
  },
  {
   "ruta": "log_graduador_seq1_en_adelante.jsonl",
   "sha256": "31c588839930e7db9eab78f1ad058637f783f033fcc72109ff144b34ce79a5e8"
  },
  {
   "ruta": "panel_diagnostico-calidad-percibida.txt",
   "sha256": "a1d6f40ea047f9a8238f4ab8a00428d814b39ebb8c84dca2401f1178aa9e50bd"
  },
  {
   "ruta": "panel_orientador-fiscal-mx.txt",
   "sha256": "07c1d6af2e6e7bc1ce24a9b00de3cc2f76a27038dadf0b2201b6608861474a2e"
  },
  {
   "ruta": "panel_promotor-de-skills.txt",
   "sha256": "5076befdc605aa674ebe2c784c3e04e4b6e5046780e32acfd1ff845d18f166d1"
  },
  {
   "ruta": "sello_diagnostico-calidad-percibida.json",
   "sha256": "b193153b1806cbb5d8407f4d0865cc5e573b4bd5102edd66fc4c5cd3087844ad"
  },
  {
   "ruta": "sello_orientador-fiscal-mx.json",
   "sha256": "0c183c67d643296d6236316fd0540c65f514a81bf878ac2f6279a77220591aec"
  },
  {
   "ruta": "sello_promotor-de-skills_MAPEO.json",
   "sha256": "96ed49a50d101b7104e5521df56653da2d05dc8ebba984f3e29b72ea3d489618"
  },
  {
   "ruta": "veredictos_v2.json",
   "sha256": "390a3345d50c56f167b21539615f5928d3b0b945172376f36b373f303645cdbf"
  }
 ],
 "log_modelo": {
  "ruta": "log_graduador_seq1_en_adelante.jsonl",
  "cabeza": "2e982e507b993a09c4828c28578d82b20dcb84ee150bd9a08117978e1b724817",
  "cola": "810406b1fd7d76bde981fd08c3aea97a6fcf78130033bc2b8c9ccfe11c713c18",
  "genesis_redactado": {
   "ruta": "log_graduador_seq0_GENESIS_redactado.json",
   "sha_entrada": "2e982e507b993a09c4828c28578d82b20dcb84ee150bd9a08117978e1b724817",
   "motivo": "la entrada 0 trae rutas privadas de la Mac (modelo_cmd)"
  }
 },
 "crudas_juez": [
  {
   "ruta": "juez_gemini_ENTRADA.txt",
   "rol": "entrada",
   "sha256": "7c3de859215126e1879b8c2d85f94845030d0bf5bc7354bd9a5eedbb03c24e11"
  },
  {
   "ruta": "juez_gemini_SALIDA_cruda.json",
   "rol": "salida",
   "sha256": "15617ad4f8625a75dad0f6219b03b59942e7bb4774d13ce9b4c91a8086eb63ff"
  }
 ],
 "afirmaciones": [
  {
   "texto": "graduador real: 18 llamadas Codex, juez Gemini ciego, dictamen 1 GRADUA 2 RECHAZA, limbo vacio",
   "evidencia": [
    "DICTAMEN.json",
    "veredictos_v2.json",
    "juez_gemini_SALIDA_cruda.json"
   ]
  },
  {
   "texto": "paneles con rutas personales reemplazadas por ~/ (redaccion declarada; sha_panel del sello es del original)",
   "evidencia": [
    "panel_diagnostico-calidad-percibida.txt",
    "panel_orientador-fiscal-mx.txt",
    "panel_promotor-de-skills.txt"
   ]
  }
 ],
 "meta": {
  "vinculo_compromiso_anterior": "adfae4ab8aad8268d85db633820273151d98afa6",
  "compromiso_fecha": "2026-11-28T23:52:09-06:00"
 },
 "compromiso_anterior_esperado": "adfae4ab8aad8268d85db633820273151d98afa6",
 "material_privado": []
}
```
