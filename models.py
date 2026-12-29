
from pydantic import BaseModel, Field
from typing import Optional


# --------------------------------------------------
# CHARACTER MODEL
# --------------------------------------------------

class Character(BaseModel):
    name: str
    age: Optional[int] = None
    role: Optional[str] = None
    personality: list[str] = Field(default_factory=list)


# --------------------------------------------------
# BOOK STORY PROFILE
# --------------------------------------------------

class StoryProfile(BaseModel):

    
    class ReaderPreferences(BaseModel):

        favourite_genres: list[str] = Field(default_factory=list)

        favourite_themes: list[str] = Field(default_factory=list)

        preferred_pacing: Optional[str] = None

        preferred_writing_style: Optional[str] = None


    title: str
    author: Optional[str] = None

    # Genre and story
    genre: list[str] = Field(default_factory=list)
    plot_summary: Optional[str] = None
    themes: list[str] = Field(default_factory=list)

    # Characters
    protagonist: Optional[Character] = None

    # Story characteristics
    setting: Optional[str] = None
    writing_style: Optional[str] = None
    pacing: Optional[str] = None

    # Relationships and development
    romance: Optional[str] = None
    character_development: Optional[str] = None
    power_progression: Optional[bool] = None

    # Series information
    is_series: Optional[bool] = None
    series_name: Optional[str] = None
    series_length: Optional[int] = None
    series_status: Optional[str] = None

    # Analysis confidence
    confidence: float = 0.0


# --------------------------------------------------
# READER PREFERENCES
# --------------------------------------------------

class ReaderPreferences(BaseModel):

    # Favourite genres
    favourite_genres: list[str] = Field(
        default_factory=list
    )

    # Favourite story themes
    favourite_themes: list[str] = Field(
        default_factory=list
    )

    # Preferred storytelling
    preferred_pacing: Optional[str] = None

    preferred_writing_style: Optional[str] = None

    # Other preferences
    favourite_characters: list[str] = Field(
        default_factory=list
    )

    romance_preference: Optional[str] = None

    series_preference: Optional[str] = None

    # Things the reader dislikes
    disliked_genres: list[str] = Field(
        default_factory=list
    )

    disliked_themes: list[str] = Field(
        default_factory=list
    )
