"""Entry point for the role-based football academy management system."""

import importlib

from services.player_service import add_player, view_player, search_player, update_player, delete_player
from services.program_service import add_program, view_program, search_program, update_program, delete_program
from services.batch_service import add_batch, view_batch, search_batch, delete_batch
from services.coach_service import add_coach, view_coach, search_coach, delete_coach
from services.attendance_service import (mark_attendance, view_attendance, search_attendance, update_attendance,
                                         delete_attendance, total_present_players, attendance_percentage)
from services.fee_service import add_fee_record, view_fees, pay_fee, view_pending_fees
from services.auth_service import create_default_users, login, add_staff, view_users, delete_staff

mysql_connector = importlib.import_module("mysql.connector")

# ---------------------------------------------------------------
# PERMISSION TABLE - who can do what.
# Each option is: (menu text, function to run, roles allowed)
# A role that is not in the list never sees that option.
# ---------------------------------------------------------------
OWNER = ("owner",)
BOTH = ("owner", "staff")

MENUS = [
    ("Players", [                                   # both roles: full access
        ("Add player", add_player, BOTH),
        ("Search player", search_player, BOTH),
        ("View players", view_player, BOTH),
        ("Update player", update_player, BOTH),
        ("Delete player", delete_player, BOTH),
    ]),
    ("Programs", [                                  # staff: add and view only
        ("Add program", add_program, BOTH),
        ("View programs", view_program, BOTH),
        ("Search program", search_program, OWNER),
        ("Update program fees", update_program, OWNER),
        ("Delete program", delete_program, OWNER),
    ]),
    ("Batches", [                                   # staff: add and view only
        ("Add batch", add_batch, BOTH),
        ("View batches", view_batch, BOTH),
        ("Search batch", search_batch, OWNER),
        ("Delete batch", delete_batch, OWNER),
    ]),
    ("Coaches", [                                   # owner only
        ("Add coach", add_coach, OWNER),
        ("Search coach", search_coach, OWNER),
        ("View coaches", view_coach, OWNER),
        ("Delete coach", delete_coach, OWNER),
    ]),
    ("Attendance", [                                # staff: all except delete, total present, percentage
        ("Mark attendance", mark_attendance, BOTH),
        ("View attendance", view_attendance, BOTH),
        ("Search player attendance", search_attendance, BOTH),
        ("Update attendance", update_attendance, BOTH),
        ("Delete attendance", delete_attendance, OWNER),
        ("Total present players", total_present_players, OWNER),
        ("Attendance percentage", attendance_percentage, OWNER),
    ]),
    ("Fees", [                                      # both roles: full access
        ("Add fee record", add_fee_record, BOTH),
        ("View fees", view_fees, BOTH),
        ("Pay fee", pay_fee, BOTH),
        ("View pending fees", view_pending_fees, BOTH),
    ]),
    ("Users (staff accounts)", [                    # owner only
        ("Add staff account", add_staff, OWNER),
        ("View users", view_users, OWNER),
        ("Delete staff account", delete_staff, OWNER),
    ]),
]


def allowed_options(options, role):
    """Keep only the options this role is allowed to use."""
    return [option for option in options if role in option[2]]


def run_menu(title, options, role):
    """Show a sub-menu with only the options allowed for this role."""
    options = allowed_options(options, role)
    while True:
        print("\n--- " + title + " ---")
        for number, option in enumerate(options, start=1):
            print(str(number) + ". " + option[0])
        exit_number = len(options) + 1
        print(str(exit_number) + ". Exit")
        try:
            choice = int(input("Enter your choice: "))
        except ValueError:
            print("Enter number only!!!")
            continue
        if choice == exit_number:
            break
        elif 1 <= choice <= len(options):
            try:
                options[choice - 1][1]()      # run the chosen function
            except ValueError:
                print("Invalid value entered! The operation was cancelled.")
            except TypeError:
                print("Invalid data type found! The operation was cancelled.")
            except mysql_connector.Error as error:
                print("Database error:", error.msg)
        else:
            print("Invalid choice!")


def main_menu(username, role):
    """Main menu after login. Returns True to log out, False to quit the program."""
    # only show modules that have at least one option for this role
    modules = [m for m in MENUS if allowed_options(m[1], role)]
    while True:
        print("\n====== FOOTBALL ACADEMY MANAGEMENT SYSTEM ======")
        print("Logged in as:", username, "(" + role + ")")
        for number, module in enumerate(modules, start=1):
            print(str(number) + ". " + module[0])
        logout_number = len(modules) + 1
        exit_number = len(modules) + 2
        print(str(logout_number) + ". Logout")
        print(str(exit_number) + ". Exit")
        try:
            choice = int(input("Enter your choice: "))
        except ValueError:
            print("Enter number only!!!")
            continue
        if choice == logout_number:
            return True
        elif choice == exit_number:
            return False
        elif 1 <= choice <= len(modules):
            run_menu(modules[choice - 1][0], modules[choice - 1][1], role)
        else:
            print("Invalid choice!\nPlease try again")


create_default_users()

while True:
    print("\n====== LOGIN ======")
    username, role = login()
    if role is None:
        print("Too many wrong attempts. Closing the program.")
        break
    logout = main_menu(username, role)
    if not logout:
        print("Thank you!\nExiting from Football Academy System")
        break
    print("Logged out.")
