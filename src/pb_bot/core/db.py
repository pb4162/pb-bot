import aiosqlite
import pathlib
import logging
import typing
from ..utils.misc import PrettyTable
from datetime import datetime

logger = logging.getLogger(__name__)

class DatabaseError(Exception):
    pass


class Database:
    def __init__(self, *, path: pathlib.Path):
        self.db_path = path
        self.db: aiosqlite.Connection
        self.schema_path = "db/schema.sql"

    async def open(self):
        logger.debug(f"Connecting to database: {self.db_path.resolve()}")
        self.db = await aiosqlite.connect(self.db_path)
        self.db.row_factory = aiosqlite.Row
        with open(self.schema_path) as f:
            schema = f.read()
        await self.db.execute(schema)
        await self.db.commit()

    async def close(self):
        await self.db.close()

    async def add_birthday(
        self,
        day: int,
        month: int,
        *,
        year: typing.Optional[int] = None,
        user_id: typing.Optional[int] = None,
        name: typing.Optional[str] = None
        ):
        if not (user_id or name):
            raise DatabaseError("One of user_id or name must be specified")
        await self.db.execute(
            "INSERT INTO birthdays VALUES (?, ?, ?, ?, ?)",
            (user_id, name, day, month, year)
        )
        await self.db.commit()

    async def get_birthday(self, *, user_id: typing.Optional[int] = None, name: typing.Optional[str] = None):
        if not (user_id or name):
            raise DatabaseError("One of user_id or name must be specified")
        query = "user_id" if user_id is not None else "name"
        result = await self.db.execute_fetchall(f"SELECT * FROM birthdays WHERE {query} = (?)", (user_id or name,))
        if len(result) > 1:
            logging.warn(f"{user_id or name} has more than one entry in the birthdays table")
        return result

    async def get_all_birthdays(self):
        return await self.db.execute_fetchall("SELECT * FROM birthdays")

    async def get_todays_birthdays(self):
        today = datetime.today()
        return await self.db.execute_fetchall(
            "SELECT * FROM birthdays WHERE day = (?) AND month = (?)",
            (today.day, today.month)
        )

    async def remove_birthday(self, *, user_id: typing.Optional[int] = None, name: typing.Optional[str] = None):
        if not (user_id or name):
            raise DatabaseError("One of user_id or name must be specified")
        query = "user_id" if user_id is not None else "name"
        result = await self.db.execute(f"DELETE FROM birthdays WHERE {query} = (?)", (user_id or name,))
        await self.db.commit()

    async def pretty_dump_table(self, table_name: str):
        columns = await self.db.execute_fetchall("SELECT name FROM pragma_table_info(?)", (table_name,))
        columns = [c[0] for c in columns]
        result = await self.db.execute_fetchall(f"SELECT * FROM {table_name}")
        table = PrettyTable.default(columns)
        for row in result:
            table.add_row(row)
        return table.build_table(autoscale=True)
