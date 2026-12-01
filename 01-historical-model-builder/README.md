# Historical model builder

Downloads a company's 10-Ks from SEC EDGAR and builds a 10-year as-reported Excel model. Every subtotal is checked against the filing, with an audit sheet of thousands of checks.

## How it works

- Lives in its own repository: [financial-model-builder](https://github.com/mateubertt/financial-model-builder).
- Examples: Charter Communications (4,821 checks, 0 differences) and PayPal (2,188 checks, 0 differences), each with a browsable PDF.

**Stack:** Python, openpyxl, PyMuPDF, Excel COM, SEC EDGAR

