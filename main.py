import os
import sys
import glob
import pandas as pd

# Setup Path
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.append(root_dir)

try:
    from src.onboarding import create_onboarding_kit
    from src.neural_parser import parse_with_neural_engine
    from src.classifier import tag_transactions, interactive_classification
    from src.core.country_manager import CountryManager
except ImportError as e:
    print(f"[CRITICAL] Import failed: {e}")
    sys.exit(1)


def main():
    print("\n" + "=" * 50)
    print(" 🏛️  INTELLIGENT TAX ASSISTANT (NEURAL ENGINE)")
    print("=" * 50)

    target_path = create_onboarding_kit()
    if not target_path:
        return

    pdf_files = glob.glob(os.path.join(target_path, "*.pdf"))
    if not pdf_files:
        print(f"[!] No PDFs found in {target_path}")
        return

    full_financial_data = []

    for pdf in pdf_files:
        try:
            print(f"--- Processing: {os.path.basename(pdf)} ---")
            df_clean = parse_with_neural_engine(pdf, interactive=True)

            if df_clean is None or df_clean.empty:
                print(" [!] No transactions found.")
                continue

            df_tagged = tag_transactions(df_clean)
            df_final = interactive_classification(df_tagged)
            full_financial_data.append(df_final)

        except Exception as e:
            print(f"[ERROR] Failed on {os.path.basename(pdf)}: {e}")

    if full_financial_data:
        print("\n[*] Consolidating all data...")
        master_df = pd.concat(full_financial_data, ignore_index=True)
        manager = CountryManager()
        engine = manager.get_engine("India")
        summary = engine.get_financial_summary(master_df)
        results = engine.compute_tax_liability(summary, age=30)
        print(f"\nGross Income: {engine.currency_symbol}{results['gross_income']:,.2f}")
        print(f"Old Regime Tax: {engine.currency_symbol}{results['old_final_tax']:,.2f}")
        print(f"New Regime Tax: {engine.currency_symbol}{results['new_final_tax']:,.2f}")
    else:
        print("[!] No data available.")


if __name__ == "__main__":
    main()
