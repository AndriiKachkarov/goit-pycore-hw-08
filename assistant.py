from typing import Tuple, List, Dict, Optional, Literal, Callable, Any, Union
from functools import wraps
from collections import UserDict
from datetime import datetime, timedelta
import pickle

FILENAME = "addressbook.pkl"

# Colors for terminal output
RED_COLOR = "\033[91m"
GREEN_COLOR = "\033[92m"
END_COLOR = "\033[0m"

def save_data(book: 'AddressBook', filename: str = FILENAME) -> None:
    """
    Saves the AddressBook object to a file using pickle.
    """
    try:
        with open(filename, "wb") as f:
            # TODO: handle the annotation warning
            pickle.dump(book, f)
        print(colored_message(f"Data saved to {filename}", GREEN_COLOR))
    except Exception as e:
        print(colored_message(f"Error saving data: {e}", RED_COLOR))

def load_data(filename: str = FILENAME) -> 'AddressBook':
    """
    Loads the AddressBook object from a file using pickle.
    Returns a new AddressBook if the file is not found or corrupted.
    """
    try:
        with open(filename, "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        print(f"File '{filename}' not found. Creating a new AddressBook.")
        return AddressBook()
    except Exception as e:
        print(colored_message(f"Error loading data from '{filename}': {e}. Creating a new AddressBook.", RED_COLOR))
        return AddressBook()



def colored_message(message: str, color: str) -> str:
    """
    Cover the message in ANSI escape sequences for colored output.
    """
    return f"{color}{message}{END_COLOR}"


def input_error(func: Callable[..., str]) -> Callable[..., str]:
    """
    A decorator that handles KeyError, ValueError, and IndexError exceptions
    raised in command handler functions and returns the error message in RED.
    """

    @wraps(func)
    def inner(*args: Any, **kwargs: Any) -> str:
        try:
            return func(*args, **kwargs)
        except (ValueError, IndexError, KeyError) as e:
            return colored_message(str(e), RED_COLOR)

    return inner


class Field:
    """Base class for record fields."""

    def __init__(self, value: Any):
        self._value = value

    def __str__(self) -> str:
        return str(self.value)

    @property
    def value(self) -> Any:
        return self._value

    @value.setter
    def value(self, new_value: Any):
        self._value = new_value


class Name(Field):
    """Class for storing the contact's name. A mandatory field."""
    pass


class Phone(Field):
    """Class for storing the phone number. Includes 10-digit format validation."""

    def __init__(self, value: str):
        self._validate_phone(value)
        super().__init__(value)

    @staticmethod
    def _validate_phone(phone_number: str) -> None:
        """Checks if the phone number is a 10-digit number."""
        if not (phone_number.isdigit() and len(phone_number) == 10):
            raise ValueError("Phone number must be a 10-digit number.")

    @Field.value.setter
    def value(self, new_value: str):
        self._validate_phone(new_value)
        self._value = new_value


class Birthday(Field):
    """Class for storing the contact's birthday. Includes DD.MM.YYYY format validation."""

    def __init__(self, value: str):
        self._validate_birthday(value)
        super().__init__(datetime.strptime(value, "%d.%m.%Y").date())

    @staticmethod
    def _validate_birthday(date_str: str) -> None:
        """Checks if the date string is in DD.MM.YYYY format."""
        try:
            datetime.strptime(date_str, "%d.%m.%Y")
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")

    @Field.value.setter
    def value(self, new_value: str):
        self._validate_birthday(new_value)
        self._value = datetime.strptime(new_value, "%d.%m.%Y").date()

    def __str__(self) -> str:
        if self._value is None:
            return ""
        return self._value.strftime("%d.%m.%Y")


class Record:
    """Class for storing contact information (name, list of phones, and birthday)."""

    def __init__(self, name: str):
        self.name: Name = Name(name)
        self.phones: List[Phone] = []
        self.birthday: Optional[Birthday] = None

    def add_phone(self, phone_number: str) -> None:
        phone = Phone(phone_number)
        if self.find_phone(phone_number):
            raise ValueError(f"Phone number '{phone_number}' already exists for this contact.")
        self.phones.append(phone)

    def remove_phone(self, phone_number: str) -> None:
        phone_to_remove = self.find_phone(phone_number)
        if phone_to_remove:
            self.phones.remove(phone_to_remove)
        else:
            raise ValueError(f"Phone number '{phone_number}' not found.")

    def edit_phone(self, old_phone: str, new_phone: str) -> None:
        phone_object = self.find_phone(old_phone)
        if phone_object:
            phone_object.value = new_phone
        else:
            raise ValueError(f"Old phone number '{old_phone}' not found.")

    def find_phone(self, phone_number: str) -> Union[Phone, None]:
        for phone in self.phones:
            if phone.value == phone_number:
                return phone
        return None

    def add_birthday(self, birthday_date: str) -> None:
        if self.birthday is not None:
            raise ValueError("Birthday already set.")
        self.birthday = Birthday(birthday_date)

    def __str__(self) -> str:
        phone_str = '; '.join(p.value for p in self.phones)
        birthday_str = f", birthday: {self.birthday}" if self.birthday else ""
        return f"Contact name: {self.name.value}, phones: {phone_str}{birthday_str}"


class AddressBook(UserDict):
    """Class for storing and managing records (Record). Inherits from UserDict."""

    def add_record(self, record: Record) -> None:
        name = record.name.value
        if name in self.data:
            raise ValueError(f"Contact name '{name}' already exists.")
        self.data[name] = record
    def find_record_by_name(self, name: str) -> Union[Record, None]:
        return self.data.get(name)

    def find_record_by_phone(self, phone: str) -> Union[Record, None]:
        for record in self.data.values():
            if record.find_phone(phone):
                return record
        return None

    def delete(self, name: str) -> None:
        if name in self.data:
            del self.data[name]
        else:
            raise KeyError(f"Contact name '{name}' not found for deletion.")

    def get_upcoming_birthdays(self, days: int = 7) -> Dict[str, List[str]]:
        upcoming_birthdays: Dict[str, List[str]] = {}
        today = datetime.now().date()

        for record in self.data.values():
            if record.birthday is not None:
                birthday_date = record.birthday.value
                birthday_this_year = birthday_date.replace(year=today.year)

                if birthday_this_year < today:
                    birthday_this_year = birthday_this_year.replace(year=today.year + 1)

                time_delta = birthday_this_year - today

                if timedelta(0) <= time_delta < timedelta(days=days):
                    birthday_day = birthday_this_year.weekday()

                    if birthday_day >= 5:
                        days_to_monday = 7 - birthday_day
                        congratulation_date = birthday_this_year + timedelta(days=days_to_monday)
                    else:
                        congratulation_date = birthday_this_year

                    day_name = congratulation_date.strftime("%A")
                    name = record.name.value

                    if day_name not in upcoming_birthdays:
                        upcoming_birthdays[day_name] = []

                    upcoming_birthdays[day_name].append(name)

        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        sorted_birthdays: Dict[str, List[str]] = {}
        for day in day_order:
            if day in upcoming_birthdays:
                sorted_birthdays[day] = upcoming_birthdays[day]

        return sorted_birthdays


def parse_input(user_input: str) -> Tuple[str, List[str]]:
    args: List[str] = []
    current_arg: str = ""
    in_quotes: Optional[Literal] = None
    user_input = ' '.join(user_input.split())
    if not user_input:
        return "", []
    parts = user_input.split(maxsplit=1)
    command = parts[0].strip().lower()
    if len(parts) == 1:
        return command, []
    args_string = parts[1]
    for char in args_string:
        if in_quotes is not None:
            if char == in_quotes:
                in_quotes = None
            else:
                current_arg += char
        else:
            if char in ('"', "'"):
                in_quotes = char
            elif char == ' ':
                if current_arg:
                    args.append(current_arg)
                current_arg = ""
            else:
                current_arg += char
    if current_arg or (current_arg == "" and in_quotes is None and args_string.endswith(('"', "'")) and not args):
        args.append(current_arg)
    return command, args


@input_error
def add_contact(args: List[str], book: AddressBook) -> str:
    if len(args) < 2:
        raise ValueError("Must provide name and phone number.")
    if len(args) > 2:
        raise ValueError("Too many arguments. Expected: [name] [phone]")

    name, phone = args

    owner_record = book.find_record_by_phone(phone)

    if owner_record is not None:
        if owner_record.name.value.lower() != name.lower():
            raise ValueError(f"Phone number '{phone}' is already registered to contact '{owner_record.name.value}'.")
        else:
            raise ValueError(f"Phone number '{phone}' already exists for this contact.")

    record = book.find_record_by_name(name)
    message = "Contact updated."

    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."

    record.add_phone(phone)

    return colored_message(message, GREEN_COLOR)


@input_error
def change_contact(args: List[str], book: AddressBook) -> str:
    if len(args) < 3:
        raise ValueError("Must provide name, old phone, and new phone.")
    if len(args) > 3:
        raise ValueError("Too many arguments. Expected: [name] [old phone] [new phone]")

    name, old_phone, new_phone = args
    record = book.find_record_by_name(name)

    if record is None:
        raise KeyError(f"Contact name '{name}' not found.")

    owner_record = book.find_record_by_phone(new_phone)
    if owner_record and owner_record.name.value.lower() != name.lower():
        raise ValueError(f"New phone number '{new_phone}' is already registered to contact '{owner_record.name.value}'.")

    record.edit_phone(old_phone, new_phone)

    return colored_message("Contact updated.", GREEN_COLOR)


@input_error
def show_phone(args: List[str], book: AddressBook) -> str:
    if len(args) < 1:
        raise ValueError("Must provide contact name.")
    if len(args) > 1:
        raise ValueError("Too many arguments. Expected: [name]")

    name = args[0]
    record = book.find_record_by_name(name)

    if record is None:
        raise KeyError(f"Contact name '{name}' not found.")

    if not record.phones:
        return f"Contact {name} has no phones saved."

    return f"{name}: {'; '.join(p.value for p in record.phones)}"


@input_error
def show_all(args: List[str], book: AddressBook) -> str:
    if args:
        raise ValueError("The 'all' command does not require arguments.")

    if not book:
        return "No contacts saved."

    all_contacts: List[str] = []
    for record in book.data.values():
        all_contacts.append(str(record))

    return "\n".join(all_contacts)


@input_error
def add_birthday(args: List[str], book: AddressBook) -> str:
    if len(args) < 2:
        raise ValueError("Must provide name and birthday (DD.MM.YYYY).")
    if len(args) > 2:
        raise ValueError("Too many arguments. Expected: [name] [DD.MM.YYYY]")

    name, birthday_date = args
    record = book.find_record_by_name(name)

    if record is None:
        raise KeyError(f"Contact name '{name}' not found.")

    record.add_birthday(birthday_date)

    return colored_message("Birthday added.", GREEN_COLOR)


@input_error
def show_birthday(args: List[str], book: AddressBook) -> str:
    if len(args) < 1:
        raise ValueError("Must provide contact name.")
    if len(args) > 1:
        raise ValueError("Too many arguments. Expected: [name]")

    name = args[0]
    record = book.find_record_by_name(name)

    if record is None:
        raise KeyError(f"Contact name '{name}' not found.")

    if record.birthday:
        return f"{name}'s birthday: {record.birthday}"
    else:
        return f"{name} does not have a birthday saved."


@input_error
def birthdays(args: List[str], book: AddressBook) -> str:
    if args:
        raise ValueError("The 'birthdays' command does not require arguments.")

    upcoming = book.get_upcoming_birthdays()

    if not upcoming:
        return "No upcoming birthdays next week."

    output: List[str] = [colored_message("Upcoming birthdays:", GREEN_COLOR)]

    for day, names in upcoming.items():
        output.append(f"{day}: {', '.join(names)}")

    return "\n".join(output)


def main() -> None:
    """
    The main function that manages the command processing loop,
    including data loading and saving.
    """

    book = load_data()

    print("Welcome to the assistant bot!")

    try:
        while True:
            try:
                user_input: str = input("Enter a command: ").strip()
            except EOFError:
                # Handle Ctrl+D (EOF) gracefully
                print(colored_message("\nGood bye!", GREEN_COLOR))
                break

            if not user_input:
                continue

            command, args = parse_input(user_input)

            if command in ["close", "exit"]:
                print(colored_message("Good bye!", GREEN_COLOR))
                break

            elif command == "hello":
                print("How can I help you?")

            elif command == "add":
                print(add_contact(args, book))

            elif command == "change":
                print(change_contact(args, book))

            elif command == "phone":
                print(show_phone(args, book))

            elif command == "all":
                print(show_all(args, book))

            elif command == "add-birthday":
                print(add_birthday(args, book))

            elif command == "show-birthday":
                print(show_birthday(args, book))

            elif command == "birthdays":
                print(birthdays(args, book))

            else:
                print(colored_message("Invalid command.", RED_COLOR))

    finally:
        save_data(book)


if __name__ == "__main__":
    main()