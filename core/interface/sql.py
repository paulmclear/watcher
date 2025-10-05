import logging
import typing as t

from sqlalchemy import create_engine, MetaData, Table
from sqlalchemy.exc import NoSuchTableError

from .abstract import AbstractQuery


class QueryException(Exception): ...


class DBConnection:
    def __init__(self, db_uri=None, engine=None, connection=None):
        if connection:
            self.connection = connection
            self.engine = engine
            self.connection_mode = 'con'

        elif engine and not connection:
            self.engine = engine
            self.connection_mode = 'eng'

        elif db_uri:
            self.connection_mode = 'uri'
            self.db_uri = db_uri
            self.engine = self.init_engine()

    def init_engine(self):
        return create_engine(self.db_uri)

    def init_table(self, table_name: str):
        return Table(table_name, MetaData(), autoload_with=self.engine)

    def _exec_query(self, mode='stmt', stmt=None, cmd=None, params=None):
        if self.connection_mode in ['eng', 'uri']:
            if mode == 'stmt' and stmt is not None:
                logging.info(str(stmt).replace('\n', ' '))
                with self.engine.begin() as conn:
                    rv = conn.execute(stmt)
                    logging.info(f'{rv.rowcount} rows affected')
                    return rv

            if mode == 'text' and params and cmd:
                logging.info(str(cmd).replace('\n', ' '))
                with self.engine.begin() as conn:
                    return conn.execute(cmd, params)

            logging.error('No stmt or cmd provided')

        if self.connection_mode == 'con':
            if mode == 'stmt' and stmt is not None:
                logging.info(str(stmt).replace('\n', ' '))
                rv = self.connection.execute(stmt)
                logging.info(f'{rv.rowcount} rows affected')
                return rv

            if mode == 'text' and params and cmd:
                logging.info(str(cmd).replace('\n', ' '))
                return self.connection.execute(cmd, params)

        return None


class DBQuery(AbstractQuery):
    def __init__(self, connection: 'DBConnection'):
        self.connection = connection
        self.assigned_codes: list[str] = []

    @staticmethod
    def _dictify_results(results) -> list[dict]:
        return [dict(r) for r in results] if results else []

    @staticmethod
    def _listify_results(results, flatten=True) -> list:
        return [r[0] for r in results]

    def assign_code(self, code: str):
        """Assigns a code for this query session to prevent
        duplicate code assignment.

        Args:
            code (str): RegSight code, e.g. D001-R001
        """
        self.assigned_codes.append(code)

    def code_assigned(self, code: str) -> bool:
        """Check whether a code has been assigned in this query session.

        Args:
            code (str): RegSight code, e.g. D001-R001
        """
        return code in self.assigned_codes

    def get(
        self,
        entity_name: str,
        filter: t.Optional[dict] = None,
        all: t.Optional[bool] = True,
        **kwargs: t.Optional[dict],
    ) -> t.Any:
        tbl = self.connection.init_table(table_name=entity_name)

        stmt = tbl.select()

        if filter:
            for k, v in filter.items():
                stmt = stmt.where(tbl.c[k] == v)

        if kwargs.get('dry_run', False):
            return str(stmt)

        results = self._dictify_results(self.connection._exec_query(stmt=stmt))
        if not results:
            return None

        return results if all else results[0]

    def insert(self, entity_name: str, values: dict) -> int:
        try:
            tbl = self.connection.init_table(table_name=entity_name)

        except NoSuchTableError:
            logging.error(f'Table {entity_name} not found')
            raise QueryException('Table %s does not exist' % entity_name)

        stmt = tbl.insert()
        stmt = stmt.values(values)

        rv = self.connection._exec_query(stmt=stmt)
        logging.info('Item inserted')
        return rv.inserted_primary_key[0]

    def update(self, entity_name: str, values: dict, filter: dict):
        try:
            tbl = self.connection.init_table(table_name=entity_name)

        except NoSuchTableError:
            logging.error(f'Table {entity_name} not found')
            raise QueryException('Table %s does not exist' % entity_name)

        stmt = tbl.update()

        for k, v in filter.items():
            stmt = stmt.where(tbl.c[k] == v)

        stmt = stmt.values(values)

        rv = self.connection._exec_query(stmt=stmt)
        logging.info('Item updated')
        return rv

    def delete(self, entity_name: str, filter: t.Optional[dict] = None):
        try:
            tbl = self.connection.init_table(table_name=entity_name)

        except NoSuchTableError:
            logging.error(f'Table {entity_name} not found')
            raise QueryException('Table %s does not exist' % entity_name)

        stmt = tbl.delete()

        if filter:
            for k, v in filter.items():
                stmt = stmt.where(tbl.c[k] == v)

        rv = self.connection._exec_query(stmt)
        logging.info('Item deleted')
        return rv
