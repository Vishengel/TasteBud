from collections.abc import Callable

from nicegui import ui
from nicegui.elements.table import Table
from nicegui.events import GenericEventArguments


class PlaylistTable:
    def __init__(self, rows: list[dict], on_select_changed: Callable[[GenericEventArguments], None]):
        self.rows = rows
        self._all_rows = list(rows)
        self.has_rows: bool = len(rows) > 0
        self.on_select_changed = on_select_changed

        self.columns = [
            {"name": "idx", "label": "#", "field": "idx", "required": True, "align": "left", "sortable": True},
            {"name": "playlist_name", "label": "Name", "field": "playlist_name", "required": True, "align": "left"},
            {"name": "n_tracks", "label": "Tracks", "field": "n_tracks", "sortable": True},
            {"name": "owner", "label": "Owner", "field": "owner", "sortable": True},
            {"name": "combine", "label": "", "field": "combine", "align": "center"},
        ]

        self.table: Table = ui.table(columns=self.columns, rows=self.rows, row_key="playlist_name")
        self._install_body_slot()
        self.table.add_slot("no-data", '<div class="tb-hint q-pa-md">Enter a Spotify user ID to see playlists.</div>')
        self.table.on("row_selected_changed", self.on_select_changed)

    def update(self):
        self.table.rows = self.rows
        self.table.columns = self.columns
        self.has_rows = len(self.rows) > 0
        self.table.update()

    def set_rows(self, rows: list[dict]):
        self.rows = rows
        self._all_rows = list(rows)
        self.update()

    def filter_by_owner(self, show_only_playlists_by_user: bool, user_id: str):
        if show_only_playlists_by_user:
            self.rows = [r for r in self._all_rows if r["owner"] == user_id]
        else:
            self.rows = list(self._all_rows)
        self.update()

    def _install_body_slot(self):
        self.table.add_slot(
            "body",
            r"""
                <q-tr :props="props">
                    <q-td v-for="col in props.cols" :key="col.name" :props="props">
                        <template v-if="col.name === 'playlist_name'">
                            <a :href="props.row.url" target="_blank" rel="noopener" class="tb-link">
                                {{ props.row[col.field] }}
                            </a>
                        </template>
                        <template v-else-if="col.name !== 'combine'">
                            {{ props.row[col.field] }}
                        </template>
                        <template v-else>
                              <q-checkbox
                                v-model="props.row._selected"
                                size="xs"
                                class="no-padding no-margin"
                                toggle-order="tf"
                                @update:model-value="(val) => $parent.$emit('row_selected_changed', props.row)"
                              />
                        </template>
                    </q-td>
                </q-tr>
            """,
        )
