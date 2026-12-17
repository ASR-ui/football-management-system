"""Input validation helpers.
Each function keeps asking until the user gives a valid value, so a wrong
entry never crashes the program. ValueError and TypeError are handled here.
"""
import math
from datetime import datetime


def get_int(prompt, minimum=1, maximum=2147483647):
    """Ask for a whole number between minimum and maximum."""
    while True:
        text = input(prompt).strip()
        try:
            if "_" in text:                     # python would accept 1_000, we do not
                raise ValueError("underscore")
            number = int(text)                  # ValueError if text is 'abc', '5.5', ''
        except ValueError:
            print("Invalid input! Please enter a whole number (digits only, no decimals).")
            continue
        except TypeError:
            print("Invalid data type! Please enter a number.")
            continue
        if number < minimum or number > maximum:
            print("Number must be between", minimum, "and", maximum)
            continue
        return number


def get_float(prompt, minimum=0, maximum=99999999.99):
    """Ask for an amount (like fees). 99999999.99 is the biggest value DECIMAL(10,2) can hold."""
    while True:
        text = input(prompt).strip()
        try:
            if "_" in text:
                raise ValueError("underscore")
            number = float(text)                # ValueError if text is 'abc', ''
        except ValueError:
            print("Invalid input! Please enter an amount like 5000 or 2500.50")
            continue
        except TypeError:
            print("Invalid data type! Please enter an amount.")
            continue
        if not math.isfinite(number):           # float() accepts 'nan' and 'inf', we do not
            print("Invalid input! Please enter a real amount.")
            continue
        if number < minimum or number > maximum:
            print("Amount must be between", minimum, "and", maximum)
            continue
        return round(number, 2)


def get_date(prompt):
    """Ask for a real calendar date. Returns it as 'YYYY-MM-DD'."""
    while True:
        text = input(prompt).strip()
        try:
            date = datetime.strptime(text, "%Y-%m-%d")   # ValueError for 2026-02-30, abc, 17/10/2026
        except ValueError:
            print("Invalid date! Use YYYY-MM-DD with a real date, e.g. 2026-10-17")
            continue
        except TypeError:
            print("Invalid data type! Please enter a date.")
            continue
        return date.strftime("%Y-%m-%d")


def get_choice(prompt, options):
    """Ask until the user types one of the options (any capital/small letters). Returns the correct spelling."""
    while True:
        text = input(prompt).strip().lower()
        for option in options:
            if text == option.lower():
                return option
        print("Invalid choice! Please type one of:", ", ".join(options))
