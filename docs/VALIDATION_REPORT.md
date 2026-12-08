# Informe de validación — TEST-FACTURA-001 (Pupé Moda, Factura A 0004-00033879)
Contraste de los datos de la spec contra la imagen: **todos coinciden** (19 renglones, 18 mercadería, 28 unidades, mercadería 150.411,63, envío 14.442,98, subtotal 164.854,61, IVA 34.619,46, total 199.474,07, CAE vto. 10/12/2026).
Discrepancias documentadas (no corregidas artificialmente): (1) 21% de 164.854,61 = 34.619,47 vs 34.619,46 informado (1 centavo, redondeo); (2) el pie muestra 'IVA contenido $37.171,04', que no coincide con el IVA discriminado; no se usa en cálculos.
Lectura OCR real (Tesseract `eng`, sin preprocesado de perspectiva): 19/19 renglones interpretados; 1 cantidad mal leída (renglón 15) detectada por la validación; letra de comprobante e IVA no extraídos (avisados). No se calcula 'exactitud' global: una sola muestra.
Privacidad: la foto contiene nombre, domicilio y DNI/CUIT del comprador; el repositorio solo incluye una transcripción anonimizada.
