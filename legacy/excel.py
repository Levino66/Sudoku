# pyFile for getting and filling the grid in xlsx file
import openpyxl


def get_grid_from_xlsx(grid):
    cnt = 0
    for row in sheet.iter_rows(values_only=True):
        list_row = list(row)
        for i in range(9):
            grid[cnt][i][0] = list_row[i]
        cnt += 1
        if cnt == 9:
            break


def excel_filling(grid):
    column = 'ABCDEFGHI'
    row = [i for i in range(11, 20)]
    for n in range(9):
        for lt in range(9):
            sheet[column[lt] + str(row[n])] = grid[n][lt][0]
    workbook.save('grid.xlsx')


workbook = openpyxl.load_workbook('grid.xlsx')
sheet = workbook.active
