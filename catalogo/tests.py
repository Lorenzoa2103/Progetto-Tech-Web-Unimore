from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test.utils import override_settings

from catalogo.models import Articolo, Categoria, immaginiArticolo
from utenti.models import Profilo


class ArticleImageDeletionTests(TestCase):
    def setUp(self):
        self.media_directory = TemporaryDirectory()
        self.addCleanup(self.media_directory.cleanup)
        media_settings = override_settings(MEDIA_ROOT=self.media_directory.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)

    def make_article(self):
        user = User.objects.create_user(username='seller', password='test')
        profile = Profilo.objects.create(user=user)
        category = Categoria.objects.create(nome='Test')
        return Articolo.objects.create(
            venditore=profile,
            categoria=category,
            titolo='Test article',
            descrizione='Description',
            marca='Brand',
            taglia='M',
            prezzo='10.00',
        )

    def make_image(self, article, name='article.jpg'):
        return immaginiArticolo.objects.create(
            articolo=article,
            immagine=SimpleUploadedFile(name, b'image data'),
        )

    def test_deleting_article_removes_its_image_file(self):
        article = self.make_article()
        image = self.make_image(article)
        image_name = image.immagine.name
        storage = image.immagine.storage

        self.assertTrue(storage.exists(image_name))
        article.delete()

        self.assertFalse(storage.exists(image_name))

    def test_deleting_user_removes_profile_and_article_image_files(self):
        article = self.make_article()
        article_image = self.make_image(article)
        profile = article.venditore
        profile.foto_profilo = SimpleUploadedFile('profile.jpg', b'image data')
        profile.save()

        article_image_storage = article_image.immagine.storage
        profile_image_storage = profile.foto_profilo.storage
        article_image_name = article_image.immagine.name
        profile_image_name = profile.foto_profilo.name
        self.assertTrue(article_image_storage.exists(article_image_name))
        self.assertTrue(profile_image_storage.exists(profile_image_name))

        profile.user.delete()

        self.assertFalse(article_image_storage.exists(article_image_name))
        self.assertFalse(profile_image_storage.exists(profile_image_name))
