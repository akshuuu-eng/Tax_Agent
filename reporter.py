from fpdf import FPDF
import os
import re
from datetime import datetime


def _latin1_safe(text: str) -> str:
    """Sanitize text for classic FPDF core fonts (latin-1 only)."""
    if not text:
        return ""
    text = str(text).replace("₹", "INR ").replace("—", "-").replace("–", "-")
    return text.encode("latin-1", errors="ignore").decode("latin-1").strip()


class TaxReportPDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, 'Intelligent Tax Assistant - Tax Report', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()} | Intelligent Tax Assistant (ITA)', 0, 0, 'C')

    def chapter_title(self, label):
        self.set_font("Helvetica", 'B', 14)
        self.set_fill_color(230, 230, 230)
        self.set_text_color(0, 0, 0)
        self.cell(0, 10, _latin1_safe(label), 0, 1, 'L', 1)
        self.ln(2)


def generate_pdf_report(user_name, age, summary_data, calculation_results, filename=None, currency_symbol="INR", country="India"):
    summary_data = summary_data or {}
    calculation_results = calculation_results or {}
    safe_user = _latin1_safe(user_name) or "User"
    if filename is None:
        filename = f"Tax_Report_{safe_user}_{datetime.now().strftime('%Y%m%d')}.pdf"
    
    pdf = TaxReportPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    
    # 1. User Info
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, f"Taxpayer: {safe_user} | Age: {age}", ln=True)
    pdf.cell(0, 10, f"Date: {datetime.now().strftime('%d-%b-%Y')}", ln=True)
    pdf.ln(5)
    
    # 1. Income Details
    pdf.chapter_title("1. Income Summary")
    pdf.set_font("Helvetica", size=11)
    
    income_items = [
        ("Salary Income", summary_data.get('salary', 0)),
        ("Business Income (Net)", summary_data.get('business_inc', 0)),
        ("Short Term Capital Gains (STCG)", summary_data.get('stcg', 0)),
        ("Long Term Capital Gains (LTCG)", summary_data.get('ltcg', 0)),
        ("Other Source Income", summary_data.get('other_inc', 0)),
    ]
    
    pdf.set_fill_color(60, 60, 60)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(120, 10, "  Description", 1, 0, 'L', 1)
    curr_label = _latin1_safe("INR" if currency_symbol == "₹" else currency_symbol)
    pdf.cell(40, 10, f"Amount ({curr_label})  ", 1, 1, 'R', 1)
    
    pdf.set_text_color(0, 0, 0)
    total_income = calculation_results.get('gross_income', 0)
    
    for desc, amt in income_items:
        pdf.cell(120, 10, f"  {desc}", 1)
        pdf.cell(40, 10, f"{amt:,.2f}  ", 1, 1, 'R')
        
    pdf.set_font("Helvetica", 'B', 11)
    pdf.cell(120, 10, "  Gross Total Income", 1)
    pdf.cell(40, 10, f"{total_income:,.2f}  ", 1, 1, 'R')
    pdf.ln(8)
    
    # 2. Tax Calculation
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, "2. Tax Liability Comparison", ln=True)
    pdf.set_font("Arial", 'B', 12)
    
    old_tax = calculation_results.get('old_final_tax', 0)
    new_tax = calculation_results.get('new_final_tax', 0)
    
    pdf.set_fill_color(60, 60, 60)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(95, 10, "Regime", 1, 0, 'C', 1)
    pdf.cell(95, 10, "Tax Payable", 1, 1, 'C', 1)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", size=12)
    
    label_a = "Old Regime (With Deductions)" if country == "India" else "Strategy A (Itemized / Old)"
    label_b = "New Regime (Lower Rates)" if country == "India" else "Strategy B (Standard / New)"
    pdf.cell(95, 10, label_a, 1)
    pdf.cell(95, 10, f"{curr_label} {old_tax:,.2f}", 1, 1, 'R')
    
    pdf.cell(95, 10, label_b, 1)
    pdf.cell(95, 10, f"{curr_label} {new_tax:,.2f}", 1, 1, 'R')
    pdf.ln(5)
    
    # Recommendation
    pdf.set_font("Arial", 'B', 12)
    if old_tax < new_tax:
        savings = new_tax - old_tax
        pdf.set_text_color(0, 100, 0)
        rec_a = "OLD REGIME" if country == "India" else "STRATEGY A"
        pdf.multi_cell(0, 10, f"RECOMMENDATION: Choose {rec_a}. You save {curr_label} {savings:,.0f}")
    else:
        savings = old_tax - new_tax
        pdf.set_text_color(0, 100, 0)
        rec_b = "NEW REGIME" if country == "India" else "STRATEGY B"
        pdf.multi_cell(0, 10, f"RECOMMENDATION: Choose {rec_b}. You save {curr_label} {savings:,.0f}")
        
    pdf.set_text_color(0, 0, 0)
    
    # 3. Deductions Breakdown (Old Regime)
    pdf.ln(5)
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, "3. Deductions Breakdown", ln=True)
    pdf.set_font("Arial", size=12)
    
    deds = calculation_results.get('deductions_breakdown', {})
    for k, v in deds.items():
        if v:
            pdf.cell(100, 10, _latin1_safe(k), 1)
            pdf.cell(50, 10, f"{v:,.2f}", 1, 1, 'R')

    # 4. Agent Recommendations
    recs = calculation_results.get('recommendations', [])
    if recs:
        pdf.ln(10)
        pdf.set_font("Arial", 'B', 14)
        pdf.cell(0, 10, "4. Strategic Recommendations", ln=True)
        pdf.set_font("Arial", size=10)
        pdf.set_text_color(100, 0, 0)
        
        for r in recs:
            clean_r = _latin1_safe(r.replace("**", ""))
            if clean_r:
                pdf.multi_cell(0, 8, f"- {clean_r}")
            
        pdf.set_text_color(0, 0, 0)
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    report_path = os.path.join(root_dir, "data", "reports", filename)
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    pdf.output(report_path)
    
    return report_path
