"""Qt table model for invoice line items."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from PyQt6.QtCore import QAbstractTableModel, QModelIndex, Qt

from app.domain.models import InvoiceItem
from app.domain.money import quantize_money
from app.ui.i18n import DEFAULT_LANGUAGE, translate

DEFAULT_UNITS_BY_TYPE = {
    "service": "h",
    "goods": "Stk.",
}


@dataclass
class InvoiceItemRow:
    item_type: str = "service"
    description: str = ""
    quantity: str = "1.0"
    unit: str = "h"
    unit_price: str = "0.00"
    vat_rate: str = "0.19"

    @classmethod
    def from_item(cls, item: InvoiceItem) -> InvoiceItemRow:
        return cls(
            item_type=item.item_type,
            description=item.description,
            quantity=str(item.quantity),
            unit=item.unit,
            unit_price=str(item.unit_price),
            vat_rate=str(item.vat_rate),
        )

    def to_dict(self) -> dict[str, str]:
        return {
            "item_type": self.item_type,
            "description": self.description,
            "quantity": normalize_decimal_input(self.quantity),
            "unit": self.unit,
            "unit_price": normalize_decimal_input(self.unit_price),
            "vat_rate": normalize_decimal_input(self.vat_rate),
        }

    def is_blank(self) -> bool:
        return (
            not self.description.strip()
            and _decimal_equals(self.quantity, Decimal("1.0"))
            and self.unit.strip() == "h"
            and _decimal_equals(self.unit_price, Decimal("0.00"))
        )


class InvoiceItemTableModel(QAbstractTableModel):
    HEADER_KEYS = [
        "item_kind",
        "item_description",
        "item_quantity",
        "item_unit",
        "item_unit_price",
        "item_vat",
        "item_net",
        "item_gross",
    ]
    EDITABLE_COLUMNS = {0, 1, 2, 3, 4, 5}

    def __init__(
        self,
        rows: list[InvoiceItemRow] | None = None,
        language: str = DEFAULT_LANGUAGE,
    ) -> None:
        super().__init__()
        self._rows = rows or []
        self.language = language
        self.default_vat_rate = "0.19"

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.HEADER_KEYS)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        row = self._rows[index.row()]
        column = index.column()
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            return self._value_for(row, column)
        if role == Qt.ItemDataRole.UserRole and column == 0:
            return row.item_type
        if role == Qt.ItemDataRole.TextAlignmentRole and column in {2, 4, 5, 6, 7}:
            return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        return None

    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal:
            return translate(self.language, self.HEADER_KEYS[section])
        return str(section + 1)

    def flags(self, index: QModelIndex) -> Qt.ItemFlag:
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        flags = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled
        if index.column() in self.EDITABLE_COLUMNS:
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags

    def setData(
        self,
        index: QModelIndex,
        value: Any,
        role: int = Qt.ItemDataRole.EditRole,
    ) -> bool:
        if not index.isValid() or role != Qt.ItemDataRole.EditRole:
            return False
        if index.column() not in self.EDITABLE_COLUMNS:
            return False

        row = self._rows[index.row()]
        text = str(value)
        changed_from = index
        changed_to = index
        match index.column():
            case 0:
                previous_type = row.item_type
                row.item_type = _normalize_item_type(text)
                if row.item_type != previous_type and row.unit.strip() in {"", *DEFAULT_UNITS_BY_TYPE.values()}:
                    row.unit = DEFAULT_UNITS_BY_TYPE[row.item_type]
                    changed_to = self.index(index.row(), 3)
            case 1:
                row.description = text
            case 2:
                row.quantity = text
            case 3:
                row.unit = text
            case 4:
                row.unit_price = text
            case 5:
                row.vat_rate = text
        self.dataChanged.emit(changed_from, changed_to, [role])
        net_index = self.index(index.row(), 6)
        gross_index = self.index(index.row(), 7)
        self.dataChanged.emit(net_index, gross_index, [Qt.ItemDataRole.DisplayRole])
        return True

    def add_empty_row(self) -> None:
        position = len(self._rows)
        self.beginInsertRows(QModelIndex(), position, position)
        self._rows.append(InvoiceItemRow(vat_rate=self.default_vat_rate))
        self.endInsertRows()

    def remove_row(self, row_index: int) -> None:
        if row_index < 0 or row_index >= len(self._rows):
            return
        self.beginRemoveRows(QModelIndex(), row_index, row_index)
        self._rows.pop(row_index)
        self.endRemoveRows()

    def set_items(self, items: list[InvoiceItem]) -> None:
        self.beginResetModel()
        self._rows = [InvoiceItemRow.from_item(item) for item in items]
        self.endResetModel()

    def set_row_values(self, row_index: int, values: dict[str, str]) -> None:
        if row_index < 0:
            return
        while row_index >= len(self._rows):
            self.add_empty_row()
        row = self._rows[row_index]
        row.item_type = _normalize_item_type(values.get("item_type", row.item_type))
        row.description = values.get("description", row.description)
        row.quantity = values.get("quantity", row.quantity)
        row.unit = values.get("unit", row.unit or DEFAULT_UNITS_BY_TYPE[row.item_type])
        row.unit_price = values.get("unit_price", row.unit_price)
        row.vat_rate = values.get("vat_rate", row.vat_rate)
        self.dataChanged.emit(
            self.index(row_index, 0),
            self.index(row_index, self.columnCount() - 1),
            [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole],
        )

    def set_language(self, language: str) -> None:
        self.language = language
        if self.columnCount() > 0:
            self.headerDataChanged.emit(Qt.Orientation.Horizontal, 0, self.columnCount() - 1)
        if self.rowCount() > 0:
            self.dataChanged.emit(
                self.index(0, 0),
                self.index(self.rowCount() - 1, 0),
                [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole],
            )

    def set_vat_rate_for_all_rows(self, vat_rate: str) -> None:
        self.default_vat_rate = vat_rate
        if not self._rows:
            return
        for row in self._rows:
            row.vat_rate = vat_rate
        top_left = self.index(0, 5)
        bottom_right = self.index(len(self._rows) - 1, 7)
        self.dataChanged.emit(
            top_left,
            bottom_right,
            [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole],
        )

    def items_as_dicts(self) -> list[dict[str, str]]:
        return [row.to_dict() for row in self._rows if not row.is_blank()]

    def row_as_dict(self, row_index: int) -> dict[str, str] | None:
        if row_index < 0 or row_index >= len(self._rows):
            return None
        return self._rows[row_index].to_dict()

    def _value_for(self, row: InvoiceItemRow, column: int) -> str:
        match column:
            case 0:
                return translate(self.language, f"item_type_{row.item_type}")
            case 1:
                return row.description
            case 2:
                return row.quantity
            case 3:
                return row.unit
            case 4:
                return row.unit_price
            case 5:
                return row.vat_rate
            case 6:
                return _line_net_total(row)
            case 7:
                return _line_gross_total(row)
        return ""


def _normalize_item_type(value: str) -> str:
    normalized = value.strip().lower()
    if normalized in {"goods", "good", "ware", "waren", "produkt", "product"}:
        return "goods"
    return "service"


def _line_net_total(row: InvoiceItemRow) -> str:
    totals = _line_totals(row)
    return "" if totals is None else f"{totals[0]:.2f}"


def _line_gross_total(row: InvoiceItemRow) -> str:
    totals = _line_totals(row)
    return "" if totals is None else f"{totals[1]:.2f}"


def _line_totals(row: InvoiceItemRow) -> tuple[Decimal, Decimal] | None:
    try:
        quantity = decimal_from_user_input(row.quantity)
        unit_price = decimal_from_user_input(row.unit_price)
        vat_rate = decimal_from_user_input(row.vat_rate)
    except (InvalidOperation, ValueError):
        return None
    if quantity <= 0 or unit_price < 0 or vat_rate < 0:
        return None
    net_total = quantize_money(quantity * unit_price)
    vat_amount = quantize_money(net_total * vat_rate)
    return net_total, quantize_money(net_total + vat_amount)


def normalize_decimal_input(value: str) -> str:
    return str(decimal_from_user_input(value))


def decimal_from_user_input(value: str) -> Decimal:
    return Decimal(value.strip().replace(",", "."))


def _decimal_equals(value: str, expected: Decimal) -> bool:
    try:
        return decimal_from_user_input(value) == expected
    except (InvalidOperation, ValueError):
        return False
