"""Datenmodelle der API."""
from datetime import date
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Status(str, Enum):
    entdeckt = "entdeckt"
    evaluierung = "evaluierung"
    bid = "bid"
    no_bid = "no_bid"


class Phase(str, Enum):
    """Teamphasen nach Tuckman."""
    forming = "forming"
    storming = "storming"
    norming = "norming"
    performing = "performing"


class TenderIn(BaseModel):
    """Eingaben zu einer Ausschreibung."""
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=300)  # Titel der Ausschreibung
    client: str = Field("", max_length=200)  # Auftraggeber
    source: str = Field("", max_length=200)  # Quelle, aus der die Ausschreibung stammt
    url: str = Field("", max_length=2000)  # Link zur Ausschreibung
    status: Status = Status.entdeckt  # Stand der Entscheidung, von entdeckt bis bid oder no_bid
    phase: Phase = Phase.forming  # Teamphase nach Tuckman
    deadline: date | None = None  # Abgabefrist
    discovered: date = Field(default_factory=date.today)  # Tag, an dem die Ausschreibung entdeckt wurde
    volume_eur: float | None = Field(None, ge=0, allow_inf_nan=False)  # Auftragswert in Euro
    owner: str = Field("", max_length=200)  # verantwortliche Person
    notes: str = Field("", max_length=10000)  # Notiz
    custom: dict[str, str | float | bool | None] = Field(default_factory=dict)   # Feld-ID -> Wert

    @field_validator("url")
    @classmethod
    def only_web_links(cls, value: str) -> str:
        if value and not value.lower().startswith(("http://", "https://")):
            raise ValueError("Der Link muss mit http:// oder https:// beginnen.")
        return value


Vote = Literal["anbieten", "ablehnen"]


class Tender(TenderIn):
    id: str  # Kennung der Ausschreibung
    analysis_id: str | None = None   # gespeicherte Auswertung der Unterlagen (analysis/)
    votes: dict[str, Vote] = Field(default_factory=dict)   # Abteilungs-ID -> Rückmeldung, fehlt = offen
    example: bool = False   # erfundener Beispieleintrag


class FieldChange(BaseModel):
    """Änderbare Angaben eines eigenen Feldes. Der Typ steht nach dem Anlegen fest."""
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=60)  # Beschriftung des Feldes
    options: list[str] = Field(default_factory=list, max_length=50)   # nur für den Typ „Auswahl“
    in_table: bool = True  # Feld als Spalte in der Tabelle zeigen

    @field_validator("options")
    @classmethod
    def clean_options(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(o.strip() for o in value if o.strip()))


class CustomFieldIn(FieldChange):
    type: Literal["text", "number", "date", "boolean", "select"] = "text"  # Typ des Feldes: Text, Zahl, Datum, Ja/Nein oder Auswahl

    @model_validator(mode="after")
    def select_needs_options(self):
        if self.type == "select" and not self.options:
            raise ValueError("Eine Auswahl braucht mindestens eine Option.")
        return self


class CustomField(CustomFieldIn):
    id: str  # Kennung des Feldes


class VoteIn(BaseModel):
    vote: Vote | None   # null = wieder offen


class DepartmentIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=60)  # Name der Abteilung


class Department(DepartmentIn):
    id: str  # Kennung der Abteilung


class UserIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=60)  # Name, mit dem sich der Nutzer anmeldet
    right: Literal["sehen", "anlegen"] = "sehen"   # nur sehen oder auch Ausschreibungen und Felder anlegen
    department: str | None = None                  # gibt Rückmeldungen für diese Abteilung
    password: str | None = Field(None, min_length=10, max_length=200)   # leer = unverändert


class User(BaseModel):
    id: str  # Kennung des Nutzers
    name: str  # Name, mit dem sich der Nutzer anmeldet
    right: Literal["sehen", "anlegen", "admin"]  # Recht: nur sehen, auch anlegen oder Admin
    department: str | None = None  # Kennung der Abteilung, für die der Nutzer Rückmeldungen gibt
    has_password: bool = False   # ohne Passwort ist keine Anmeldung möglich


class StoredUser(BaseModel):
    """Nutzer, wie er gespeichert wird. Verlässt die App nur über public(), also ohne Passwort-Hash."""
    id: str  # Kennung des Nutzers
    name: str  # Name, mit dem sich der Nutzer anmeldet
    right: Literal["sehen", "anlegen", "admin"]  # Recht: nur sehen, auch anlegen oder Admin
    department: str | None = None  # Kennung der Abteilung, für die der Nutzer Rückmeldungen gibt
    password_hash: str | None = None  # Salt und scrypt-Hash des Passworts, None = keine Anmeldung möglich

    def public(self) -> User:
        return User(**self.model_dump(exclude={"password_hash"}), has_password=bool(self.password_hash) or self.right == "admin")


class LoginIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(max_length=60)  # Name des Nutzers
    password: str = Field(max_length=200)  # eingegebenes Passwort
