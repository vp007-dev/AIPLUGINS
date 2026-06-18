import pandas as pd

def export_table_to_excel(table_data, filename="output.xlsx"):

    df = pd.DataFrame(table_data)

    df.to_excel(
        filename,
        index=False
    )

    return filename