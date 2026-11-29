# Converter qsps-files (only UTF-8) into game files `.qsp`.
# stand `file_path` and run script for getting QSP-format file.

import os
import re

from typing import List, Optional, Tuple

from .tps import (
	FileName,
	LocName,
	Path,
	QspsLine,
	LocFindMode,
	ViewRegion
)
from .qsp_location import QspsLoc
from .tools import parse_string

# regexps:
# S-10: горизонтальные разделители; capture 1 — точный span имени без хвостового whitespace.
LOCATION_START = re.compile(r'^\#[ \t]*(\S(?:[^\r\n]*?\S)?)[^\S\r\n]*\r?$')
LOCATION_END = re.compile(r'^\-\-(.*)$')
# Эталонный маркер конца локации — `-- <имя> ---...` (хвост из >=3 дефисов).
# Нужен для диагностики «подозрительного закрытия»: случайный `--`-комментарий
# в колонке 0 формально легально закрывает локацию — предупреждаем, не меняя разбор.
LOCATION_END_CLEAN = re.compile(r'(?:^|\s)-{3,}\s*$')

PRINT_STRING = re.compile(r'^\*P\b')
PRINT_LINE = re.compile(r'^\*PL\b')
ACTION_START = re.compile(r'^ACT\b')
ACTION_END = re.compile(r'^END\b')
IMPLICIT_OPERATOR = re.compile(r'^("|\')')

class QspsFile():
	"""	qsps-file entity, separated in locations """
	def __init__(self, qsps_line:Optional[List[QspsLine]] = None) -> None:
		# main fields:
		self._locations:List[QspsLoc] = []
		self._loc_symbols:List[Tuple[LocName, ViewRegion]] = []
		self._src_lines:List[QspsLine] = qsps_line if qsps_line else []				# all strings of file

		# files fields
		self._input_file:Path = ''	# abspath of qsps-file

	def set_src_lines(self, file_strings:List[QspsLine]) -> None:
		""" Add source-lines at end of QspsFile. """
		if not file_strings:
			print(f'QspsFile Error: get empty list for change src for file: {self._input_file}')
			return
		self._src_lines = file_strings

	def read_from_file(self, input_file:Path) -> None:
		""" Read qsps-file and set source strings """
		if not os.path.isfile(input_file):
			print(f'[801] File {input_file} is not exist.')
			return
		self._input_file = input_file
		with open(self._input_file, 'r', encoding='utf-8-sig') as fp:
			for line in fp:	self._src_lines.append(line)

	def get_src(self) -> List[QspsLine]:
		""" Return sources qsps-lines """
		return self._src_lines

	def split_to_locations(self) -> None:
		""" Split source strings to locations """
		mode:LocFindMode = {
			'loc_name': '',
			'region': (-1, -1),
			'quote': [],
			'src_lines': []}
		offset: int = 0
		for qsps_line in self._src_lines:
			if mode['loc_name'] == '': # open string work only in open location
				match = LOCATION_START.search(qsps_line)
				if match:
					# open location
					mode['loc_name'] = match.group(1)
					mode['region'] = (offset + match.start(1), offset + match.end(1))
				else:
					# если локация ещё не открыта, пропускаем строки
					pass
			elif not mode['quote'] and LOCATION_END.search(qsps_line):
				if not LOCATION_END_CLEAN.search(qsps_line):
					# `--` закрыл локацию, но хвост не похож на маркер конца — диагностика
					print(f'Подозрительное закрытие локации "{mode["loc_name"]}", файл: {self._input_file}')
				# close location
				self._locations.append(QspsLoc(mode['loc_name'], mode['src_lines'], mode['region']))
				self._loc_symbols.append((mode['loc_name'], mode['region']))
				mode['loc_name'] = ''
				mode['src_lines'].clear()
				mode['quote'].clear()	# стек и так пуст (guard выше) — сброс на всякий случай
			else:
				parse_string(qsps_line, mode)
				mode['src_lines'].append(qsps_line)
			offset += len(qsps_line)

		if mode['loc_name'] != '':
			# локация не закрыта маркером `--` до конца файла — принудительно закрываем
			print(f'Неожиданный конец локации "{mode["loc_name"]}", файл: {self._input_file}')
			if mode['src_lines']:
				self._locations.append(QspsLoc(mode['loc_name'], mode['src_lines'], mode['region']))
				self._loc_symbols.append((mode['loc_name'], mode['region']))
			mode['loc_name'] = ''
			mode['src_lines'].clear()
			mode['quote'].clear()

	def append_location(self, location:QspsLoc) -> None:
		""" Add location in QspsFile """
		self._locations.append(location)

	def get_locations(self) -> List[QspsLoc]:
		""" Return list of locaions """
		return self._locations

	def get_loc_symbols(self) -> List[Tuple[LocName, ViewRegion]]:
		return self._loc_symbols

	def file_name(self) -> FileName:
		return os.path.splitext(os.path.split(self._input_file)[1])[0]

	def file_path(self) -> Path:
		return self._input_file
