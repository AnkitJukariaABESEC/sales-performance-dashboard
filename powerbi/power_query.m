// ============================================================================
// Power Query M Script (load cleaned synthetic Star Schema CSVs from data/clean/)
// Replace FolderPath with your local absolute path in Power BI Desktop.
// ============================================================================

let
    FolderPath = "d:\Data Analytics project\data\clean\",
    Source = Csv.Document(
        File.Contents(FolderPath & "fact_sales.csv"),
        [Delimiter=",", Columns=15, Encoding=65001, QuoteStyle=QuoteStyle.None]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"sales_id", type text},
        {"order_date_key", Int64.Type},
        {"ship_date_key", Int64.Type},
        {"product_id", Int64.Type},
        {"region_id", Int64.Type},
        {"segment_id", Int64.Type},
        {"rep_id", Int64.Type},
        {"quantity", Int64.Type},
        {"unit_price", Currency.Type},
        {"gross_sales", Currency.Type},
        {"discount_amount", Currency.Type},
        {"net_sales", Currency.Type},
        {"fulfillment_days", Int64.Type},
        {"is_promo_applied", Int64.Type},
        {"order_status", type text}
    })
in
    ChangedTypes
