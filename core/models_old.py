from django.db import models
from django.contrib.auth.models import User

class ClassificationType(models.TextChoices):
    GRADE = 'grade', 'Grade Wise'
    LEVEL = 'level', 'Level Wise'
    NONE = 'none', 'None/Direct'

class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    classification_type = models.CharField(max_length=10, choices=ClassificationType.choices)
    def __str__(self):
        return self.name

class Blog(models.Model):
    title = models.CharField(max_length=255)
    image = models.ImageField(upload_to='blogs/images/')
    content = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

class Testimonial(models.Model):
    name = models.CharField(max_length=255)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.content[:30]}"
    
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    categories = models.ManyToManyField(Category, blank=True)
    # Individual fields for each model type - easier to manage and filter
    readings = models.ManyToManyField('reading.Reading', blank=True, related_name='user_profiles', help_text="Select readings from the categories above")
    activities = models.ManyToManyField('vocabulary.GenericActivity', blank=True, related_name='user_profiles', help_text="Select vocabulary activities from the categories above")
    grammar_categories = models.ManyToManyField('grammar.GrammarCategory', blank=True, related_name='user_profiles', help_text="Select grammar categories from the categories above")
    
    # Beginner phonics items
    beginner_sound_activities = models.ManyToManyField('phonics.SoundActivity', blank=True, related_name='beginner_user_profiles', help_text="Select beginner sound activities")
    beginner_blends = models.ManyToManyField('phonics.Blend', blank=True, related_name='beginner_user_profiles', help_text="Select beginner blends")
    beginner_rhyming = models.ManyToManyField('phonics.Rhyming', blank=True, related_name='beginner_user_profiles', help_text="Select beginner rhyming words")
    beginner_tricky_words = models.ManyToManyField('phonics.TrickyWord', blank=True, related_name='beginner_user_profiles', help_text="Select beginner tricky words")
    beginner_phases = models.ManyToManyField('phonics.Phase', blank=True, related_name='beginner_user_profiles', help_text="Select beginner phases")
    
    # Intermediate phonics items
    intermediate_sound_activities = models.ManyToManyField('phonics.SoundActivity', blank=True, related_name='intermediate_user_profiles', help_text="Select intermediate sound activities")
    intermediate_blends = models.ManyToManyField('phonics.Blend', blank=True, related_name='intermediate_user_profiles', help_text="Select intermediate blends")
    intermediate_rhyming = models.ManyToManyField('phonics.Rhyming', blank=True, related_name='intermediate_user_profiles', help_text="Select intermediate rhyming words")
    intermediate_tricky_words = models.ManyToManyField('phonics.TrickyWord', blank=True, related_name='intermediate_user_profiles', help_text="Select intermediate tricky words")
    intermediate_alternative_spellings = models.ManyToManyField('phonics.AlternativeSpelling', blank=True, related_name='intermediate_user_profiles', help_text="Select intermediate alternative spellings")
    intermediate_identify_words = models.ManyToManyField('phonics.IdentifyWords', blank=True, related_name='intermediate_user_profiles', help_text="Select intermediate identify words")

    def __str__(self):
        return f"{self.user.username}'s Profile"