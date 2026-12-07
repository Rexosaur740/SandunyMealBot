import datetime as dt
from io import BytesIO
from typing import Sequence

import pandas as pd
import xlsxwriter
from sqlalchemy import Row

SHEETNAME = 'Питание за {date}'


def get_excel_file(sql_rows_list: Sequence[Row], date: dt.date) -> bytes:
    rows_list = []
    for row in sql_rows_list:
        rows_list.append(
            [
                ' '.join((row.last_name, row.first_name)),
                row.lunch_amount,
                row.dinner_amount
            ]
        )
    df = pd.DataFrame(rows_list, columns=('Сотрудник', 'Обеды', 'Ужины'))
    total_row = pd.DataFrame({
        'Сотрудник': ['Итого'],
        'Обеды': [df['Обеды'].sum()],
        'Ужины': [df['Ужины'].sum()]
    })
    full_df = pd.concat([df, total_row], ignore_index=True)
    full_df.replace({float('nan'): None}, inplace=True)

    excel_file = BytesIO()

    with xlsxwriter.Workbook(excel_file) as writer:
        worksheet = writer.add_worksheet(
            SHEETNAME.format(date=date.strftime('%d.%m.%Y'))
        )

        for col_num, header in enumerate(full_df.columns):
            worksheet.write(0, col_num, header)

        for row_num, row in enumerate(full_df.iterrows(), start=1):
            row_data = row[1]
            worksheet.write_row(row_num, 0, row_data)

        worksheet.set_column('A:A', 30)
        worksheet.set_column('B:B', 10)
        worksheet.set_column('C:C', 10)

    return excel_file.getvalue()
