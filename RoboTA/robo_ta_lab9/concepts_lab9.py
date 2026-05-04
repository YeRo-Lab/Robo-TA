from dataclasses import dataclass
from typing import Dict, List

@dataclass
class Concept:
    qid: str
    title: str
    canonical: str
    paraphrase_seeds: List[str]
    completion_keywords: List[str]

CONCEPTS: List[Concept] = [
    Concept(
        "Q0",
        "General Lab 9 question outside the preset concepts",
        "This category is for student questions that do not clearly fit any of the preset Lab 9 concepts. Respond with direct but still limited guidance, without giving away the assignment answer or full solution.",
        [
            "My question does not match one of the lab categories.",
            "I have a general question about the assignment.",
            "I am confused about something not covered by the preset concepts.",
            "This is outside Q1 through Q9.",
        ],
        ["general", "other", "outside", "unclear", "different"],
    ),
    Concept(
        "Q1",
        "Why won't WeatherMonth or WeatherComputation compile or why are the tests not finding my classes or methods?",
        "Lab 9 requires WeatherMonth and WeatherComputation to match the UML and provided method signatures exactly, with correct names, declarations, and compilation behavior.",
        [
            "Why do the tests say they cannot find WeatherMonth?",
            "Why won't WeatherComputation compile?",
            "Did I name a method wrong in Lab 9?",
            "Why are the declaration tests failing?",
        ],
        ["WeatherMonth", "WeatherComputation", "UML", "compile", "method signature", "declarations"],
    ),
    Concept(
        "Q2",
        "How does readMaxTempFile work in Activity 1?",
        "Lab 9 Activity 1 requires readMaxTempFile to open the named file, read day and temperature pairs, and store each max temperature at index day-1 only when the day is in range.",
        [
            "How do I read MaxTemperature.txt into the array?",
            "Why do I store the value at index n minus 1?",
            "What if the day number is out of range?",
            "How should Scanner nextInt be used in readMaxTempFile?",
        ],
        ["readMaxTempFile", "Scanner", "day-1", "maxTemperature", "file", "range"],
    ),
    Concept(
        "Q3",
        "Why is my WeatherMonth toString output wrong in Activity 1?",
        "Lab 9 Activity 1 requires toString to print the month name and a Day/Max table, replacing -999 with N/A and using the exact field widths shown in the handout.",
        [
            "How do I print N/A instead of -999?",
            "Why does my toString spacing not match?",
            "How wide should the Day and Max columns be?",
            "Why is my WeatherMonth output formatting failing tests?",
        ],
        ["toString", "N/A", "-999", "String.format", "Day", "Max"],
    ),
    Concept(
        "Q4",
        "How do the WeatherComputation methods work in Activity 2?",
        "Lab 9 Activity 2 requires averageTemperature, highestTemperature, lowestTemperature, and numberMissing to process an array while ignoring -999 as missing data.",
        [
            "How do I compute the average without counting -999?",
            "How do I find the highest or lowest valid temperature?",
            "How do I count missing temperature values?",
            "Why do I ignore -999 in WeatherComputation?",
        ],
        ["averageTemperature", "highestTemperature", "lowestTemperature", "numberMissing", "-999", "ignore missing"],
    ),
    Concept(
        "Q5",
        "Why are my Activity 2 temperature computations wrong?",
        "Lab 9 Activity 2 expects valid temperatures to be included, -999 values to be excluded from average/high/low, and missing values to be counted correctly.",
        [
            "Why is my average temperature wrong?",
            "Why does highestTemperature or lowestTemperature fail when -999 is present?",
            "Why is numberMissing returning the wrong count?",
            "What should happen if some array entries are missing?",
        ],
        ["average", "highest", "lowest", "numberMissing", "-999", "valid values"],
    ),
    Concept(
        "Q6",
        "How do I add minTemperature support in Activity 3?",
        "Lab 9 Activity 3 requires adding the minTemperature array, accessors and mutators, constructor initialization to -999, setDayMinTemp, and readMinTempFile mirroring the max-temperature logic.",
        [
            "How do I add the minTemperature field and methods?",
            "Should minTemperature be initialized like maxTemperature?",
            "How does readMinTempFile work?",
            "How is setDayMinTemp supposed to behave?",
        ],
        ["minTemperature", "setDayMinTemp", "readMinTempFile", "initialize to -999", "constructor", "Activity 3"],
    ),
    Concept(
        "Q7",
        "Why is my Day Max Min display or toString wrong in Activity 3?",
        "Lab 9 Activity 3 requires both displayWeatherMonth and toString to include a Min column with the same spacing style as Max, single tabs in displayWeatherMonth, and 10-character width in toString.",
        [
            "How do I add the Min column correctly?",
            "Why does my toString spacing fail when I add min temperatures?",
            "Should displayWeatherMonth and toString format Min the same way?",
            "How should N/A appear for the minimum temperature values?",
        ],
        ["Min column", "displayWeatherMonth", "toString", "tabs", "10 characters", "N/A"],
    ),
    Concept(
        "Q8",
        "How do the HDD and CDD methods work in the postlab?",
        "Lab 9 postlab requires hdd, cdd, monthHdd, and monthCdd to use the average of max and min temperatures, return 0.0 for missing or invalid data, and sum daily values across the month.",
        [
            "How do I calculate HDD and CDD for one day?",
            "What if max or min is -999?",
            "What if max is less than min?",
            "How do monthHdd and monthCdd use the daily methods?",
        ],
        ["hdd", "cdd", "monthHdd", "monthCdd", "65.0", "average temperature"],
    ),
    Concept(
        "Q9",
        "Why are my tests, declarations, formatting, or Web-CAT checks still failing in Lab 9?",
        "Lab 9 is strict about UML compliance, exact method signatures, array handling, formatting, missing-data rules, and passing the provided tests and Web-CAT submission checks.",
        [
            "Why are the Lab 9 tests still failing?",
            "Why does Web-CAT or Checkstyle fail even when my code mostly works?",
            "What does the UML require exactly in Lab 9?",
            "Why do formatting or missing-data edge cases break my score?",
        ],
        ["tests", "Web-CAT", "UML", "formatting", "edge cases", "compile"],
    ),
]

CONCEPT_BY_ID: Dict[str, Concept] = {c.qid: c for c in CONCEPTS}
CONCEPT_IDS = [c.qid for c in CONCEPTS]
