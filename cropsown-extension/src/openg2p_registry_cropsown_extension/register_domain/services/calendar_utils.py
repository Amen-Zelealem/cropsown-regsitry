

def start_day_of_ethiopian(year) -> int:
    """returns first day of that Ethiopian year"""
    new_year_day = (year // 100) - (year // 400) - 4
    if (year - 1) % 4 == 3:
        new_year_day += 1
    return new_year_day


def to_ethiopian(year, month, date) -> tuple:
    """Ethiopian date string representation of provided Gregorian date"""
    inputs = (year, month, date)
    if 0 in inputs or [data.__class__ for data in inputs].count(int) != 3:
        raise ValueError("That date could not be converted. Enter a real day, month and year.")

    if month == 10 and date >= 5 and date <= 14 and year == 1582:
        raise ValueError("That date does not exist: 5 to 14 October 1582 were skipped when the Gregorian calendar began.")

    gregorian_months = [0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    ethiopian_months = [0, 30, 30, 30, 30, 30, 30, 30, 30, 30, 5, 30, 30, 30, 30]

    if (year % 4 == 0 and year % 100 != 0) or year % 400 == 0:
        gregorian_months[2] = 29

    ethiopian_year = year - 8

    if ethiopian_year % 4 == 3:
        ethiopian_months[10] = 6
    else:
        ethiopian_months[10] = 5

    new_year_day = start_day_of_ethiopian(year - 8)

    until = 0
    for i in range(1, month):
        until += gregorian_months[i]
    until += date

    if ethiopian_year % 4 == 0:
        tahissas = 26
    else:
        tahissas = 25

    if year < 1582:
        ethiopian_months[1] = 0
        ethiopian_months[2] = tahissas
    elif until <= 277 and year == 1582:
        ethiopian_months[1] = 0
        ethiopian_months[2] = tahissas
    else:
        tahissas = new_year_day - 3
        ethiopian_months[1] = tahissas

    m = 0
    for m in range(1, ethiopian_months.__len__()):
        if until <= ethiopian_months[m]:
            if m == 1 or ethiopian_months[m] == 0:
                ethiopian_date = until + (30 - tahissas)
            else:
                ethiopian_date = until
            break
        else:
            until -= ethiopian_months[m]

    if m > 10:
        ethiopian_year += 1

    order = [0, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 1, 2, 3, 4]
    ethiopian_month = order[m]

    return (
        ethiopian_date,
        ethiopian_month,
        ethiopian_year,
    )


def ethiopian_date_text(value) -> str:
    """A stored (Gregorian) date as staff see it in the date picker: DD/MM/YYYY on the
    Ethiopian calendar. Used in validation messages, so a message quotes the same date
    the form shows."""
    day, month, year = to_ethiopian(value.year, value.month, value.day)
    return f"{day:02d}/{month:02d}/{year:04d}"
