import copy
import excel
# Amount of notes is decreasing
# Amount of numbers is increasing


def filling_notes():  # Right after creating of the grid
    for i in range(9):
        for j in range(9):
            number = grid[i][j][0]
            if number != 0:
                amount_of_nums_in_rows[i] += 1
                amount_of_nums_in_columns[j] += 1
                amount_of_nums_in_boxes[i // 3 * 3 + j // 3] += 1
                grid[i][j][1] = [0] * 10
                grid[i // 3 * 3 + (i % 3 + 1) % 3][j // 3 * 3 + (j % 3 + 1) % 3][1][number] = 0  # notes
                grid[i // 3 * 3 + (i % 3 + 1) % 3][j // 3 * 3 + (j % 3 + 2) % 3][1][number] = 0  # in
                grid[i // 3 * 3 + (i % 3 + 2) % 3][j // 3 * 3 + (j % 3 + 1) % 3][1][number] = 0  # 3x3
                grid[i // 3 * 3 + (i % 3 + 2) % 3][j // 3 * 3 + (j % 3 + 2) % 3][1][number] = 0  # cages
                for k in range(9):
                    grid[i][k][1][number] = 0  # notes in rows
                    grid[k][j][1][number] = 0  # notes in columns


def note_killer(r, c, v):  # When number appears, notes disappear
    if grid[r][c][0] == 0:

        amount_of_nums_in_rows[r] += 1
        amount_of_nums_in_columns[c] += 1
        amount_of_nums_in_boxes[r // 3 * 3 + c // 3] += 1

        grid[r][c][0] = v
        grid[r][c][1] = [0] * 10
        for i in range(1, 9):
            grid[r][(c + i) % 9][1][v] = 0
            grid[(r + i) % 9][c][1][v] = 0
        grid[r // 3 * 3 + (r + 1) % 3][c // 3 * 3 + (c + 1) % 3][1][v] = 0
        grid[r // 3 * 3 + (r + 1) % 3][c // 3 * 3 + (c - 1) % 3][1][v] = 0
        grid[r // 3 * 3 + (r - 1) % 3][c // 3 * 3 + (c + 1) % 3][1][v] = 0
        grid[r // 3 * 3 + (r - 1) % 3][c // 3 * 3 + (c - 1) % 3][1][v] = 0


def single_note_in_a_cell():  # Filling numbers with the only 1 note
    old_grid = copy.deepcopy(grid)
    for r in range(9):
        for c in range(9):
            notes_numbers_in_a_cell = grid[r][c][1]
            if grid[r][c][0] == 0:
                max_note = max(notes_numbers_in_a_cell)
                if max_note == sum(notes_numbers_in_a_cell):
                    note_killer(r, c, max_note)

    return grid != old_grid


def repeated_once_note():
    old_grid = copy.deepcopy(grid)
    for num in range(1, 10):
        cnt = 0
        for col_row in range(9):
            cnt += 1
            nums_in_row = 0
            nums_in_col = 0
            nums_in_blo = 0
            for i in range(9):
                if (nums_in_row <= 1) and (grid[col_row][i][1][num] == num):
                    nums_in_row += 1
                    index_col_in_row = i
                if (nums_in_col <= 1) and (grid[i][col_row][1][num] == num):
                    nums_in_col += 1
                    index_of_row_in_col = i
                if (nums_in_blo <= 1) and (grid[(col_row % 3) * 3 + i // 3][col_row // 3 * 3 + i % 3][1][num] == num):
                    nums_in_blo += 1
                    index_blo = [(col_row % 3) * 3 + i // 3, col_row // 3 * 3 + i % 3]
            if nums_in_row == 1:
                note_killer(col_row, index_col_in_row, num)
            if nums_in_col == 1:
                note_killer(index_of_row_in_col, col_row, num)
            if nums_in_blo == 1:
                note_killer(index_blo[0], index_blo[1], num)
    return grid != old_grid


def open_groups_of_two():    # Открытые пары
    old_grid = copy.deepcopy(grid)
    for i in range(9):
        for j in range(9):
            if grid[i][j][1].count(0) == 8:
                # flag_of_changes_in_rows = False
                # flag_of_changes_in_columns = False
                # flag_of_changes_in_boxes = False
                notes_in_a_cell = [note for note in grid[i][j][1] if note != 0]

                # check in a row
                if amount_of_nums_in_rows[i] < 7:
                    for col in range(j + 1, 9):
                        if grid[i][j][1] == grid[i][col][1]:
                            for k in range(9):
                                if (not (k in (j, col))) and grid[i][k][0] == 0 and (
                                        grid[i][k][1][notes_in_a_cell[0]] == notes_in_a_cell[0] or grid[i][k][1][
                                    notes_in_a_cell[1]] == notes_in_a_cell[1]):
                                    grid[i][k][1][notes_in_a_cell[0]] = 0
                                    grid[i][k][1][notes_in_a_cell[1]] = 0
                                    print("rows worked", grid != old_grid)

                # check in a column
                if amount_of_nums_in_columns[j] < 7:
                    for row in range(i + 1, 9):
                        if grid[i][j][1] == grid[row][j][1]:
                            for k in range(9):
                                if (not (k in (i, row))) and grid[k][j][0] == 0 and (
                                        grid[k][j][1][notes_in_a_cell[0]] == notes_in_a_cell[0] or grid[k][j][1][
                                    notes_in_a_cell[1]] == notes_in_a_cell[1]):
                                    grid[k][j][1][notes_in_a_cell[0]] = 0
                                    grid[k][j][1][notes_in_a_cell[1]] = 0
                                    print("columns worked", grid != old_grid)

                # check in a box
                index_of_a_box = i // 3 * 3 + j // 3
                index_of_a_cell_in_a_box = i % 3 * 3 + j % 3
                if amount_of_nums_in_boxes[index_of_a_box] < 7:
                    for inbox in range(index_of_a_cell_in_a_box + 1, 9):
                        if grid[i][j][1] == grid[i // 3 * 3 + inbox // 3][j // 3 * 3 + inbox % 3][1]:
                            for k in range(9):
                                if (not (k in (index_of_a_cell_in_a_box, inbox))) and grid[i // 3 * 3 + k // 3][j // 3 * 3 + k % 3][0] == 0 and (
                                        grid[i // 3 * 3 + k // 3][j // 3 * 3 + k % 3][1][notes_in_a_cell[0]] == notes_in_a_cell[0] or grid[i // 3 * 3 + k // 3][j // 3 * 3 + k % 3][1][
                                    notes_in_a_cell[1]] == notes_in_a_cell[1]):
                                    grid[i // 3 * 3 + k // 3][j // 3 * 3 + k % 3][1][notes_in_a_cell[0]] = 0
                                    grid[i // 3 * 3 + k // 3][j // 3 * 3 + k % 3][1][notes_in_a_cell[1]] = 0
                                    print("boxes worked", grid != old_grid)

    return grid != old_grid


def open_groups_of_three():    # Открытые тройки
    old_grid = copy.deepcopy(grid)
    for i in range(9):
        for j in range(9):
            if grid[i][j][1].count(0) >= 7:

                notes_in_a_cell = [note for note in grid[i][j][1] if note != 0]
                notes_in_a_group_of_three = [note for note in notes_in_a_cell]

                # check in a row
                if amount_of_nums_in_rows[i] < 6:
                    for col in range(j + 1, 9):
                        if grid[i][j][1] == grid[i][col][1]:
                            for k in range(9):
                                if (not (k in (j, col))) and grid[i][k][0] == 0 and (
                                        grid[i][k][1][notes_in_a_cell[0]] == notes_in_a_cell[0] or grid[i][k][1][
                                    notes_in_a_cell[1]] == notes_in_a_cell[1]):
                                    grid[i][k][1][notes_in_a_cell[0]] = 0
                                    grid[i][k][1][notes_in_a_cell[1]] = 0
                                    print("rows worked", grid != old_grid)
                                    break

                # check in a column
                if amount_of_nums_in_columns[j] < 6:
                    for row in range(i + 1, 9):
                        if grid[i][j][1] == grid[row][j][1]:
                            for k in range(9):
                                if (not (k in (i, row))) and grid[k][j][0] == 0 and (
                                        grid[k][j][1][notes_in_a_cell[0]] == notes_in_a_cell[0] or grid[k][j][1][
                                    notes_in_a_cell[1]] == notes_in_a_cell[1]):
                                    grid[k][j][1][notes_in_a_cell[0]] = 0
                                    grid[k][j][1][notes_in_a_cell[1]] = 0
                                    print("columns worked", grid != old_grid)
                                    break

                # check in a box
                index_of_a_box = i // 3 * 3 + j // 3
                index_of_a_cell_in_a_box = i % 3 * 3 + j % 3
                if amount_of_nums_in_boxes[index_of_a_box] < 6:
                    for inbox in range(index_of_a_cell_in_a_box + 1, 9):
                        if grid[i][j][1] == grid[i // 3 * 3 + inbox // 3][j // 3 * 3 + inbox % 3][1]:
                            for k in range(9):
                                if (not (k in (index_of_a_cell_in_a_box, inbox))) and grid[i // 3 * 3 + k // 3][j // 3 * 3 + k % 3][0] == 0 and (
                                        grid[i // 3 * 3 + k // 3][j // 3 * 3 + k % 3][1][notes_in_a_cell[0]] == notes_in_a_cell[0] or grid[i // 3 * 3 + k // 3][j // 3 * 3 + k % 3][1][
                                    notes_in_a_cell[1]] == notes_in_a_cell[1]):
                                    grid[i // 3 * 3 + k // 3][j // 3 * 3 + k % 3][1][notes_in_a_cell[0]] = 0
                                    grid[i // 3 * 3 + k // 3][j // 3 * 3 + k % 3][1][notes_in_a_cell[1]] = 0
                                    print("boxes worked", grid != old_grid)
                                    break

    return grid != old_grid


def grid_writing():
    for i in range(9):  # Filling the grid by lines
        a = list(map(int, input().split()))
        for j in range(9):
            grid[i][j][0] = a[j]
    return 1


def is_grid_full():
    for i in range(9):
        for j in range(9):
            if grid[i][j][0] == 0:
                return False
    return True


def print_grid_by_numbers():
    for line in grid:  # printing the grid by NUMBERS
        for cell in line:
            print(cell[0], end=" ")
        print()
    print()


def print_grid_by_notes():
    for line in grid:  # printing the grid by NOTES
        for cell in line:
            print(cell[1], end=" ")
        print()
    print()


amount_of_nums_in_rows = [0]*9
amount_of_nums_in_columns = [0]*9
amount_of_nums_in_boxes = [0]*9

grid = [[[0, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]] for j in range(9)] for i in range(9)]  # making the grid

# print('1 - Get the grid from grid.xlsx')
# print('2 - Write the grid by hand')


excel.get_grid_from_xlsx(grid)
filling_notes()
#    elif type_of_filling == '2':
#        print('Write the grid')
#        grid_writing()
#        grid_correct = 'n'
#        while grid_correct != 'y':
#            grid_correct = 'y'
#            if input('Did you write the grid correctly? y/n, default = y') == 'n':
#                print('Write the right grid')
#                grid_writing()
#        break

# print()
# print()


# From here the solving starts
sniac = True
ron = True
opn = True
while sniac or ron:
    sniac = single_note_in_a_cell()
    ron = repeated_once_note()
    opn = open_groups_of_two()

print()

print_grid_by_numbers()
print_grid_by_notes()

if is_grid_full():
    print('Solved')
else:
    print('Not solved, needs more methods')
print(amount_of_nums_in_rows, amount_of_nums_in_columns, amount_of_nums_in_boxes)
excel.excel_filling(grid)
