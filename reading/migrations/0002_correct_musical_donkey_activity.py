from django.db import migrations


def correct_activity_content(apps, schema_editor):
    Reading = apps.get_model("reading", "Reading")
    TrueFalseActivity = apps.get_model("reading", "TrueFalseActivity")
    MatchingPair = apps.get_model("reading", "MatchingPair")

    reading = Reading.objects.filter(slug="the-musical-donkey").first()
    if reading is None:
        return

    TrueFalseActivity.objects.filter(
        reading=reading,
        statement="The mongoose was a loyal pet that protected the baby",
        is_true=True,
    ).update(statement="The donkey believed he was a great singer.")
    TrueFalseActivity.objects.filter(
        reading=reading,
        statement="The mother checked the baby first before getting angry at the mongoose",
        is_true=False,
    ).update(
        statement="The jackal warned the donkey that singing would wake the farmer and his dogs.",
        is_true=True,
    )
    MatchingPair.objects.filter(
        reading=reading,
        question="The Mongoose",
        response="Fought bravely to save the infant",
    ).update(question="The Farmer", response="Woke up and beat the donkey")
    MatchingPair.objects.filter(
        reading=reading,
        question="The Snake",
        response="Tried to hurt the sleeping baby",
    ).update(question="The Lesson", response="There is a right time and place for everything")


def restore_activity_content(apps, schema_editor):
    Reading = apps.get_model("reading", "Reading")
    TrueFalseActivity = apps.get_model("reading", "TrueFalseActivity")
    MatchingPair = apps.get_model("reading", "MatchingPair")

    reading = Reading.objects.filter(slug="the-musical-donkey").first()
    if reading is None:
        return

    TrueFalseActivity.objects.filter(
        reading=reading,
        statement="The donkey believed he was a great singer.",
        is_true=True,
    ).update(statement="The mongoose was a loyal pet that protected the baby")
    TrueFalseActivity.objects.filter(
        reading=reading,
        statement="The jackal warned the donkey that singing would wake the farmer and his dogs.",
        is_true=True,
    ).update(
        statement="The mother checked the baby first before getting angry at the mongoose",
        is_true=False,
    )
    MatchingPair.objects.filter(
        reading=reading,
        question="The Farmer",
        response="Woke up and beat the donkey",
    ).update(question="The Mongoose", response="Fought bravely to save the infant")
    MatchingPair.objects.filter(
        reading=reading,
        question="The Lesson",
        response="There is a right time and place for everything",
    ).update(question="The Snake", response="Tried to hurt the sleeping baby")


class Migration(migrations.Migration):

    dependencies = [
        ("reading", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(correct_activity_content, restore_activity_content),
    ]
