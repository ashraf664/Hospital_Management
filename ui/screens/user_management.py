"""Service-backed staff account creation screen."""

from collections.abc import Callable
import logging
import sqlite3

import customtkinter as ctk

from models.enums import UserRole
from services import PersistenceConflictError, PersistenceError
from services.user_administration_service import UserAdministrationService
from services.session import AuthenticatedSession
from ui.styles import (
    COLORS,
    THEME_COLORS,
    font,
    style_button,
    style_entry,
    style_panel,
)


_LOGGER = logging.getLogger(__name__)
_ROLE_OPTIONS = (
    ("user_management_role_admin", UserRole.ADMIN),
    ("user_management_role_doctor", UserRole.DOCTOR),
    ("user_management_role_receptionist", UserRole.RECEPTIONIST),
)


class UserManagementScreen(ctk.CTkFrame):
    def __init__(
        self,
        master: ctk.CTk,
        session: AuthenticatedSession,
        user_administration: UserAdministrationService,
        on_back: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color=COLORS["navy"])
        self.session = session
        self.user_administration = user_administration
        self.on_back = on_back
        self._rtl = self.master.localization.is_rtl
        self._anchor = "e" if self._rtl else "w"
        self._justify = "right" if self._rtl else "left"
        self._role_options = {
            self.master.localization.t(key): role
            for key, role in _ROLE_OPTIONS
        }
        self._build()

    def _build(self) -> None:
        page = ctk.CTkFrame(self, fg_color=COLORS["navy"])
        page.pack(fill="both", expand=True, padx=44, pady=34)

        header = ctk.CTkFrame(page, fg_color=COLORS["navy"])
        header.pack(fill="x", pady=(0, 24))
        back_button = ctk.CTkButton(
            header,
            text=self.master.localization.t("back_to_dashboard"),
            width=150,
            command=self.on_back,
        )
        back_button.pack(side="right" if self._rtl else "left")
        style_button(back_button, primary=False)
        ctk.CTkLabel(
            header,
            text=self.master.localization.t("user_management_title"),
            text_color=COLORS["text"],
            font=font(24, weight="bold"),
            anchor=self._anchor,
        ).pack(side="left" if self._rtl else "right")

        card = ctk.CTkFrame(page, corner_radius=16, width=560)
        style_panel(card)
        card.pack(anchor="n", fill="x", padx=80, pady=12)
        card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            card,
            text=self.master.localization.t("user_management_card_title"),
            font=font(18, weight="bold", language=self.master.localization.language),
            anchor=self._anchor,
            justify=self._justify,
        ).grid(row=0, column=0, padx=30, pady=(28, 8), sticky="ew")
        ctk.CTkLabel(
            card,
            text=(
                self.master.localization.t("user_management_description")
            ),
            wraplength=460,
            justify=self._justify,
            anchor=self._anchor,
            text_color=THEME_COLORS["muted"],
            font=font(13, language=self.master.localization.language),
        ).grid(row=1, column=0, padx=30, pady=(0, 16), sticky="ew")

        self.username = ctk.CTkEntry(
            card,
            height=40,
            placeholder_text=self.master.localization.t("username"),
            justify=self._justify,
            font=font(14, language=self.master.localization.language),
        )
        style_entry(self.username)
        self.username.grid(row=2, column=0, padx=30, pady=7, sticky="ew")
        self.password = ctk.CTkEntry(
            card,
            height=40,
            placeholder_text=self.master.localization.t(
                "user_management_temporary_password"
            ),
            justify=self._justify,
            show="*",
            font=font(14, language=self.master.localization.language),
        )
        style_entry(self.password)
        self.password.grid(row=3, column=0, padx=30, pady=7, sticky="ew")
        self.role = ctk.CTkOptionMenu(
            card,
            values=list(self._role_options),
            height=40,
            anchor=self._anchor,
            font=font(14, language=self.master.localization.language),
        )
        self.role.set(next(iter(self._role_options)))
        self.role.grid(row=4, column=0, padx=30, pady=7, sticky="ew")

        self.feedback = ctk.CTkLabel(
            card,
            text="",
            wraplength=460,
            text_color="#c2413b",
            justify=self._justify,
            anchor=self._anchor,
            font=font(13, language=self.master.localization.language),
        )
        self.feedback.grid(row=5, column=0, padx=30, pady=(8, 4), sticky="ew")
        ctk.CTkButton(
            card,
            text=self.master.localization.t("user_management_create_account"),
            height=42,
            command=self._create_account,
            font=font(14, weight="bold", language=self.master.localization.language),
        ).grid(row=6, column=0, padx=30, pady=(8, 28), sticky="ew")

    def _create_account(self) -> None:
        username = self.username.get().strip()
        password = self.password.get()
        self.password.delete(0, "end")
        if not username:
            self._show_feedback(
                self.master.localization.t("user_management_username_required")
            )
            return
        if len(password) < 12:
            self._show_feedback(
                self.master.localization.t(
                    "user_management_password_too_short"
                )
            )
            return

        selected_role = self._role_options[self.role.get()]
        try:
            created = self.user_administration.create_user(
                self.session.session_token,
                username,
                password,
                selected_role,
            )
        except ValueError:
            self._show_feedback(
                self.master.localization.t(
                    "user_management_username_required"
                )
            )
        except PermissionError:
            self._show_feedback(
                self.master.localization.t(
                    "user_management_permission_denied"
                )
            )
        except PersistenceConflictError:
            self._show_feedback(
                self.master.localization.t(
                    "user_management_username_in_use"
                )
            )
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Could not create a staff account.")
            self._show_feedback(
                self.master.localization.t("user_management_save_failed")
            )
        else:
            self.username.delete(0, "end")
            self._show_feedback(
                self.master.localization.t(
                    "user_management_account_created",
                    username=username,
                    user_id=created.user_id,
                ),
                error=False,
            )

    def _show_feedback(self, message: str, *, error: bool = True) -> None:
        self.feedback.configure(
            text=message,
            text_color="#c2413b" if error else "#278357",
        )
