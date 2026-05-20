"""Qt table model for invoice line items."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from PyQt6.QtCore import QAbstractTableModel, QModelIndex, Qt

from app.domain.models import InvoiceItem
from app.ui.i18n import DEFAULT_LANGUAGE, translate


@dataclass
class InvoiceItemRow:
    description: str = ""
    quantity: str = "1.0"
    unit: str = "h"
    unit_price: str = "0.00"
    vat_rate: str = "0.19"

    @classmethod
    def from_item(cls, item: InvoiceItem) -> InvoiceItemRow:
        return cls(
            description=item.description,
            quantity=str(item.quantity),
            unit=item.unit,
            unit_price=str(item.unit_price),
            vat_rate=str(item.vat_rate),
        )

    def to_dict(self) -> dict[str, str]:
        return {
            "description": self.description,
            "quantity": self.quantity,
            "unit": self.unit,
            "unit_price": self.unit_price,
            "vat_rate": self.vat_rate,
        }


class InvoiceItemTableModel(QAbstractTableModel):
    HEADER_KEYS = [
        "item_description",
        "item_quantity",
        "item_unit",
        "item_unit_price",
        "item_vat",
        "item_net",
    ]
    EDITABLE_COLUMNS = {0, 1, 2, 3, 4}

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
        if role == Qt.ItemDataRole.TextAlignmentRole and column in {1, 3, 4, 5}:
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
        match index.column():
            case 0:
                row.description = text
            case 1:
                row.quantity = text
            case 2:
                row.unit = text
            case 3:
                row.unit_price = text
            case 4:
                row.vat_rate = text
        self.dataChanged.emit(index, index, [role])
        total_index = self.index(index.row(), 5)
        self.dataChanged.emit(total_index, total_index, [Qt.ItemDataRole.DisplayRole])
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

    def set_language(self, language: str) -> None:
        self.language = language
        if self.columnCount() > 0:
            self.headerDataChanged.emit(Qt.Orientation.Horizontal, 0, self.columnCount() - 1)

    def set_vat_rate_for_all_rows(self, vat_rate: str) -> None:
        self.default_vat_rate = vat_rate
        if not self._rows:
            return
        for row in self._rows:
            row.vat_rate = vat_rate
        top_left = self.index(0, 4)
        bottom_right = self.index(len(self._rows) - 1, 5)
        self.dataChanged.emit(
            top_left,
            bottom_right,
            [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole],
        )

    def items_as_dicts(self) -> list[dict[str, str]]:
        return [row.to_dict() for row in self._rows if row.description.strip()]

    def _value_for(self, row: InvoiceItemRow, column: int) -> str:
        match column:
            case 0:
                return row.description
            case 1:
                return row.quantity
            case 2:
                return row.unit
            case 3:
                return row.unit_price
            case 4:
                return row.vat_rate
            case 5:
                return _line_net_total(row)
        return ""


def _line_net_total(row: InvoiceItemRow) -> str:
    try:
        item = InvoiceItem.model_validate(row.to_dict())
    except (InvalidOperation, ValueError):
        return ""
    return f"{item.net_total:.2f}"
