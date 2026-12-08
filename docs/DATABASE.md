# Base de datos
Implementadas en `models.py`: Store, User, Category, CategoryAttribute, Supplier, Product, ProductVariant, ProductImage, CommercialDocument, Invoice, InvoiceLine,
InvoiceLineVariantAllocation, StockMovement, CostHistory, SupplierDictionary, AIAnalysis, AuditLog.
**Pendientes** de la spec: Role, SupplierProductMapping, DocumentPage, GoodsReceipt, GoodsReceiptLine, InventorySession, InventoryCount, AIFieldResult, ImportJob, ExportJob, ExternalProduct, ExternalVariant.
Restricciones clave: SKU único por comercio, `stock >= 0`, clave fiscal única de factura, idempotency key única en movimientos. Migración inicial generada desde los modelos (no ejecutada).
