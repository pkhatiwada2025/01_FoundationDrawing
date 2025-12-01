def load_excel_parameters(file_path="Foundation_Input_new.xlsx"):
#     """Reads Excel and returns a structured dictionary configuration."""
#     try:
#         # --- NEW PATH LOGIC START ---
#         # 1. Get the folder where THIS script (config_loader.py) lives
#         base_dir = os.path.dirname(os.path.abspath(__file__))
        
#         # 2. Join it with the filename to get the full absolute path
#         # This works no matter where your terminal is sitting.
#         full_path = os.path.join(base_dir, file_path)
        
#         print(f"📂 Loading parameters from: {full_path}")
#         # --- NEW PATH LOGIC END ---

#         xls = pd.ExcelFile(full_path) # Use full_path here