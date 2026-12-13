// ============================================================================
// Power Query M Scripts (load from local Star Schema CSVs or Oracle)
// Replace FolderPath with your local path when opening in Power BI Desktop.
// ============================================================================

// Example: fact_sales query from CSV
let
    FolderPath = "d:\Data Analytics project\data\star_schema\",
    Source = Csv.Document(
        File.Contents(FolderPath & "fact_sales.csv"),
        [Delimiter=",", Columns=10, Encoding=65001, QuoteStyle=QuoteStyle.None]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"sales_id", type text},
        {"date_key", Int64.Type},
        {"product_id", Int64.Type},
        {"region_id", Int64.Type},
        {"segment_id", Int64.Type},
        {"rep_id", Int64.Type},
        {"sales_amount", Currency.Type},
        {"discount_amount", Currency.Type},
        {"net_sales", Currency.Type},
        {"customer_age", Int64.Type}
    })
in
    ChangedTypes
