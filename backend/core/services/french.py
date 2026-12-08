"""French for work, five minutes a day. Thirty lessons that go from saying
hello to getting through a job interview in French. Each one has six phrases
(with how to say them), one short rule, and three quiz questions. A lesson is
done when the quiz is passed (two of three); a failed lesson comes back.

The owner speaks basic French already, so the lessons move fast and stay on
what a remote engineer needs: meetings, email, describing work, interviews.
"""
from django.utils import timezone

from ..models import FrenchLesson

# Each lesson: (level, title, goal, [(french, english, how to say it)], rule, [(question, [options], index of the right one)])
LESSONS = [
    ('A1', 'Hello and goodbye at work', 'Greet a colleague the right way at any hour.', [
        ('Bonjour, comment allez-vous ?', 'Hello, how are you? (polite)', 'bon-ZHOOR, ko-mon ta-lay VOO'),
        ('Ça va bien, merci. Et vous ?', 'I am well, thank you. And you?', 'sa va bee-AN, mair-SEE. ay VOO'),
        ('Bonsoir à tous.', 'Good evening, everyone.', 'bon-SWAR a TOOS'),
        ('Enchanté de faire votre connaissance.', 'Pleased to meet you.', 'on-shon-TAY duh fair votr ko-nay-SONS'),
        ('Bonne journée !', 'Have a good day!', 'bun zhoor-NAY'),
        ('À demain.', 'See you tomorrow.', 'a duh-MAN'),
    ], 'Use "vous" with people at work until they say "tu". "Bonjour" until about 6 pm, then "Bonsoir".', [
        ('It is 8 pm and you join a call. You say:', ['Bonjour', 'Bonsoir', 'Bonne nuit'], 1),
        ('"Enchanté" means:', ['Excuse me', 'Pleased to meet you', 'Thank you'], 1),
        ('With a new manager you say:', ['Comment vas-tu ?', 'Comment allez-vous ?', 'Ça roule ?'], 1),
    ]),
    ('A1', 'Introducing yourself', 'Say who you are and what you do.', [
        ("Je m'appelle Nicodemus.", 'My name is Nicodemus.', 'zhuh ma-PEL'),
        ('Je suis ingénieur en informatique.', 'I am a computer engineer.', 'zhuh swee an-zhay-NYUR on an-for-ma-TEEK'),
        ('Je viens du Cameroun.', 'I come from Cameroon.', 'zhuh vee-AN dew ka-muh-ROON'),
        ("J'habite à Bamenda.", 'I live in Bamenda.', 'zha-BEET a'),
        ('Je travaille comme développeur.', 'I work as a developer.', 'zhuh tra-VAI kom day-vlo-PUR'),
        ("J'ai trois ans d'expérience.", 'I have three years of experience.', 'zhay trwa zon dex-pay-ree-ONS'),
    ], 'A job comes with no "un" or "une": "Je suis ingénieur", not "Je suis un ingénieur".', [
        ('"I am a developer" is:', ['Je suis un développeur', 'Je suis développeur', "J'ai développeur"], 1),
        ('"J\'habite à Bamenda" means:', ['I work in Bamenda', 'I live in Bamenda', 'I come from Bamenda'], 1),
        ('"I have three years of experience":', ["Je suis trois ans d'expérience", "J'ai trois ans d'expérience", "J'ai trois années expérience"], 1),
    ]),
    ('A1', 'Numbers and time', 'Say an hour and fix a meeting time.', [
        ('Il est neuf heures.', 'It is nine o\'clock.', 'eel ay nuh VUR'),
        ('La réunion est à quatorze heures trente.', 'The meeting is at 14:30.', 'la ray-ew-NYON ay ta ka-TORZ ur TRONT'),
        ('Dans dix minutes.', 'In ten minutes.', 'don dee mee-NEWT'),
        ("Aujourd'hui, demain, hier.", 'Today, tomorrow, yesterday.', 'oh-zhoor-DWEE, duh-MAN, ee-YAIR'),
        ('Lundi prochain.', 'Next Monday.', 'lan-DEE pro-SHAN'),
        ('Quelle heure est-il chez vous ?', 'What time is it where you are?', 'kel UR ay-TEEL shay VOO'),
    ], 'French work life uses the 24 hour clock: 3 pm is "quinze heures".', [
        ('"quinze heures" is:', ['5 am', '3 pm', '5 pm'], 1),
        ('"demain" means:', ['Yesterday', 'Today', 'Tomorrow'], 2),
        ('"In ten minutes":', ['Dans dix minutes', 'À dix minutes', 'En dix minuits'], 0),
    ]),
    ('A1', 'To be and to have', 'The two verbs behind most sentences.', [
        ('Je suis prêt.', 'I am ready.', 'zhuh swee PRAY'),
        ('Nous sommes une petite équipe.', 'We are a small team.', 'noo som ewn puh-TEET ay-KEEP'),
        ("J'ai une question.", 'I have a question.', 'zhay ewn kes-TYON'),
        ('Vous avez raison.', 'You are right.', 'voo za-VAY ray-ZON'),
        ('Il est en réunion.', 'He is in a meeting.', 'eel ay ton ray-ew-NYON'),
        ("Nous avons un problème.", 'We have a problem.', 'noo za-VON an pro-BLEM'),
    ], 'être: je suis, tu es, il est, nous sommes, vous êtes, ils sont. avoir: j\'ai, tu as, il a, nous avons, vous avez, ils ont.', [
        ('"We are" is:', ['Nous avons', 'Nous sommes', 'Nous êtes'], 1),
        ('"Vous avez raison" means:', ['You have a reason', 'You are right', 'You are ready'], 1),
        ('"I have a question":', ['Je suis une question', "J'ai une question", "J'a une question"], 1),
    ]),
    ('A1', 'Your work in the present', 'Say what you do every day.', [
        ("Je développe des applications web.", 'I build web applications.', 'zhuh day-vuh-LOP'),
        ('Je travaille avec Python et Django.', 'I work with Python and Django.', 'zhuh tra-VAI a-VEK'),
        ('Je gère les données de recherche.', 'I manage research data.', 'zhuh ZHAIR lay do-NAY duh ruh-SHAIRSH'),
        ("J'écris du code tous les jours.", 'I write code every day.', 'zhay-KREE dew KOD too lay ZHOOR'),
        ("J'enseigne l'informatique.", 'I teach computer science.', 'zhon-SEN-yuh lan-for-ma-TEEK'),
        ('Je résous des problèmes techniques.', 'I solve technical problems.', 'zhuh ray-ZOO day pro-BLEM tek-NEEK'),
    ], 'Most verbs end in -er: je travaille, tu travailles, il travaille, nous travaillons, vous travaillez, ils travaillent.', [
        ('"I manage research data":', ['Je gère les données de recherche', 'Je gérer les données', 'Je suis les données'], 0),
        ('"J\'enseigne" means:', ['I learn', 'I teach', 'I sign'], 1),
        ('"We work" is:', ['Nous travaillez', 'Nous travaillons', 'Nous travaillent'], 1),
    ]),
    ('A1', 'Polite requests', 'Ask for things without sounding rude.', [
        ("S'il vous plaît.", 'Please.', 'seel voo PLAY'),
        ('Pourriez-vous répéter, s\'il vous plaît ?', 'Could you repeat, please?', 'poo-ree-ay VOO ray-pay-TAY'),
        ('Je voudrais poser une question.', 'I would like to ask a question.', 'zhuh voo-DRAY po-ZAY'),
        ('Pouvez-vous parler plus lentement ?', 'Can you speak more slowly?', 'poo-vay VOO par-LAY plew lont-MON'),
        ('Merci beaucoup.', 'Thank you very much.', 'mair-SEE bo-KOO'),
        ('Je vous en prie.', 'You are welcome.', 'zhuh voo zon PREE'),
    ], '"Je voudrais" (I would like) is always softer and better than "Je veux" (I want).', [
        ('The polite way to ask for something:', ['Je veux', 'Je voudrais', 'Donne-moi'], 1),
        ('"plus lentement" means:', ['louder', 'more slowly', 'later'], 1),
        ('You answer "Merci" with:', ['Je vous en prie', "S'il vous plaît", 'Pardon'], 0),
    ]),
    ('A1', 'The computer and the office', 'Name the things you work with.', [
        ("L'ordinateur et l'écran.", 'The computer and the screen.', 'lor-dee-na-TUR ay lay-KRON'),
        ('Le clavier et la souris.', 'The keyboard and the mouse.', 'luh kla-vee-AY ay la soo-REE'),
        ('Un fichier, un dossier.', 'A file, a folder.', 'an fee-shee-AY, an do-see-AY'),
        ('Le mot de passe.', 'The password.', 'luh mo duh PASS'),
        ('La base de données.', 'The database.', 'la baz duh do-NAY'),
        ('Le serveur est en panne.', 'The server is down.', 'luh sair-VUR ay ton PAN'),
    ], 'Every noun is "le" or "la". Learn the word with it: "la base", "le serveur", "le logiciel" (software).', [
        ('"le mot de passe" is:', ['the username', 'the password', 'the keyboard'], 1),
        ('"The server is down":', ['Le serveur est en panne', 'Le serveur est bas', 'Le serveur est fini'], 0),
        ('"un fichier" is:', ['a folder', 'a file', 'a screen'], 1),
    ]),
    ('A1', 'Questions', 'Ask who, what, where, when, why and how.', [
        ('Qui est responsable du projet ?', 'Who is in charge of the project?', 'kee ay res-pon-SABL'),
        ("Qu'est-ce que vous cherchez ?", 'What are you looking for?', 'kes-kuh voo shair-SHAY'),
        ('Où est le document ?', 'Where is the document?', 'oo ay luh do-kew-MON'),
        ('Quand commence la réunion ?', 'When does the meeting start?', 'kon ko-MONS'),
        ('Pourquoi ça ne marche pas ?', 'Why does it not work?', 'poor-KWA sa nuh marsh PA'),
        ('Comment puis-je vous aider ?', 'How can I help you?', 'ko-MON pweezh voo zay-DAY'),
    ], 'Qui (who), que (what), où (where), quand (when), pourquoi (why), comment (how), combien (how much).', [
        ('"Quand" means:', ['Where', 'When', 'How'], 1),
        ('"Why does it not work?":', ['Pourquoi ça ne marche pas ?', 'Comment ça marche ?', 'Où ça marche ?'], 0),
        ('"combien" means:', ['how', 'how much', 'which'], 1),
    ]),
    ('A1', 'In a meeting', 'Follow and take part in a simple meeting.', [
        ('On commence ?', 'Shall we start?', 'on ko-MONS'),
        ("Je suis d'accord.", 'I agree.', 'zhuh swee da-KOR'),
        ("Je ne suis pas d'accord.", 'I do not agree.', 'zhuh nuh swee pa da-KOR'),
        ('Je partage mon écran.', 'I am sharing my screen.', 'zhuh par-TAZH mon nay-KRON'),
        ('Vous m\'entendez ?', 'Can you hear me?', 'voo mon-ton-DAY'),
        ('Votre micro est coupé.', 'Your microphone is off.', 'votr mee-KRO ay koo-PAY'),
    ], '"On" is used all the time for "we": "On commence" is "we start".', [
        ('"Je suis d\'accord" means:', ['I am ready', 'I agree', 'I am late'], 1),
        ('"Can you hear me?":', ["Vous m'entendez ?", 'Vous me voyez ?', 'Vous écoutez ?'], 0),
        ('"On commence" means:', ['He starts', 'We start', 'It is finished'], 1),
    ]),
    ('A1', 'Saying no and negatives', 'Say what you do not do, know or have.', [
        ('Je ne comprends pas.', 'I do not understand.', 'zhuh nuh kom-PRON pa'),
        ('Je ne sais pas encore.', 'I do not know yet.', 'zhuh nuh say pa zon-KOR'),
        ("Ce n'est pas grave.", 'It is not serious. No problem.', 'suh nay pa GRAV'),
        ("Je n'ai pas accès.", 'I do not have access.', 'zhuh nay pa zak-SAY'),
        ('Ça ne fonctionne plus.', 'It does not work any more.', 'sa nuh fonk-SYON plew'),
        ('Pas de problème.', 'No problem.', 'pa duh pro-BLEM'),
    ], 'Wrap the verb with ne ... pas: "je sais" becomes "je ne sais pas". "ne ... plus" means "no longer".', [
        ('"I do not understand":', ['Je comprends pas ne', 'Je ne comprends pas', 'Je pas comprends'], 1),
        ('"ne ... plus" means:', ['not yet', 'no longer', 'never'], 1),
        ('"Je n\'ai pas accès" means:', ['I have access', 'I do not have access', 'I do not have time'], 1),
    ]),
    ('A2', 'Email: opening and closing', 'Start and end a work email correctly.', [
        ('Bonjour Madame, Bonjour Monsieur,', 'Dear Madam, Dear Sir,', 'ma-DAM, muh-SYUH'),
        ('Je vous écris au sujet de...', 'I am writing to you about...', 'zhuh voo zay-KREE o sew-ZHAY duh'),
        ('Veuillez trouver ci-joint mon CV.', 'Please find my CV attached.', 'vuh-YAY troo-VAY see-ZHWAN'),
        ("Je reste à votre disposition.", 'I remain at your disposal.', 'zhuh rest a votr dees-po-zee-SYON'),
        ("Dans l'attente de votre réponse.", 'Looking forward to your reply.', 'don la-TONT duh votr ray-PONS'),
        ('Cordialement,', 'Kind regards,', 'kor-dyal-MON'),
    ], 'A French work email always opens with "Bonjour" and a title, and closes with "Cordialement" or "Bien cordialement".', [
        ('The usual closing of a work email:', ['Bisous', 'Cordialement', 'Salut'], 1),
        ('"ci-joint" means:', ['attached', 'signed', 'urgent'], 0),
        ('"au sujet de" means:', ['instead of', 'about', 'thanks to'], 1),
    ]),
    ('A2', 'The past: what you did', 'Talk about finished work with the passé composé.', [
        ("J'ai développé un système de gestion scolaire.", 'I built a school management system.', 'zhay day-vlo-PAY'),
        ("J'ai travaillé trois ans comme ingénieur.", 'I worked three years as an engineer.', 'zhay tra-va-YAY'),
        ("J'ai obtenu mon master en 2024.", "I got my Master's in 2024.", 'zhay ob-tuh-NEW'),
        ("J'ai corrigé le bug hier.", 'I fixed the bug yesterday.', 'zhay ko-ree-ZHAY'),
        ('Nous avons livré le projet à temps.', 'We delivered the project on time.', 'noo za-VON lee-VRAY'),
        ('Je suis arrivé en retard.', 'I arrived late.', 'zhuh swee za-ree-VAY on ruh-TAR'),
    ], 'Past = avoir + the verb ending in -é: "j\'ai travaillé". A few verbs of movement use être: "je suis arrivé", "je suis allé".', [
        ('"I worked":', ["J'ai travaillé", 'Je suis travaillé', "J'ai travailler"], 0),
        ('"I arrived":', ["J'ai arrivé", 'Je suis arrivé', 'Je arrivé'], 1),
        ('"Nous avons livré le projet" means:', ['We read the project', 'We delivered the project', 'We left the project'], 1),
    ]),
    ('A2', 'The future: what you will do', 'Promise and plan.', [
        ('Je vais envoyer le rapport ce soir.', 'I am going to send the report tonight.', 'zhuh vay zon-vwa-YAY'),
        ('Nous allons tester demain.', 'We are going to test tomorrow.', 'noo za-LON tes-TAY'),
        ('Je vous rappellerai lundi.', 'I will call you back on Monday.', 'zhuh voo ra-pel-RAY'),
        ('Ce sera prêt vendredi.', 'It will be ready on Friday.', 'suh suh-RA pray von-druh-DEE'),
        ("Je m'en occupe.", 'I will take care of it.', 'zhuh mon no-KEWP'),
        ('On verra.', 'We will see.', 'on vay-RA'),
    ], 'The easy future: aller + verb. "Je vais envoyer" (I am going to send). It works for almost everything.', [
        ('"I am going to send":', ['Je vais envoyer', 'Je suis envoyer', "J'ai envoyer"], 0),
        ('"Je m\'en occupe" means:', ['I am busy', 'I will take care of it', 'I am leaving'], 1),
        ('"Ce sera prêt vendredi" means:', ['It was ready on Friday', 'It will be ready on Friday', 'It is ready today'], 1),
    ]),
    ('A2', 'Describing a project', 'Explain what a system does and for whom.', [
        ("C'est une application pour les écoles.", 'It is an application for schools.', 'say tewn a-plee-ka-SYON'),
        ('Elle permet de gérer les notes et les frais.', 'It lets you manage marks and fees.', 'el pair-MAY duh zhay-RAY'),
        ('Les utilisateurs sont les enseignants et les parents.', 'The users are teachers and parents.', 'lay zew-tee-lee-za-TUR'),
        ("J'ai conçu la base de données.", 'I designed the database.', 'zhay kon-SEW'),
        ('Le système est en production depuis deux ans.', 'The system has been live for two years.', 'duh-PWEE duh ZON'),
        ('Cela a réduit le travail de plusieurs jours.', 'That cut the work by several days.', 'suh-LA a ray-DWEE'),
    ], '"depuis" + a length of time + present tense means "for ... and still going": "Je travaille ici depuis un an".', [
        ('"depuis deux ans" means:', ['two years ago', 'for two years, still now', 'in two years'], 1),
        ('"J\'ai conçu" means:', ['I designed', 'I knew', 'I counted'], 0),
        ('"Elle permet de" means:', ['It forbids', 'It lets you', 'It asks to'], 1),
    ]),
    ('A2', 'Your skills', 'Say what you can do and how well.', [
        ('Je maîtrise Python et SQL.', 'I have mastered Python and SQL.', 'zhuh may-TREEZ'),
        ("J'ai de bonnes connaissances en React.", 'I have good knowledge of React.', 'duh bun ko-nay-SONS'),
        ('Je sais automatiser des tâches.', 'I know how to automate tasks.', 'zhuh say o-to-ma-tee-ZAY day TASH'),
        ("Je suis à l'aise avec Linux.", 'I am comfortable with Linux.', 'a LEZ a-VEK'),
        ("J'apprends vite.", 'I learn fast.', 'zha-PRON veet'),
        ('Je suis rigoureux et autonome.', 'I am thorough and independent.', 'ree-goo-RUH ay o-to-NOM'),
    ], '"savoir" + verb for a skill ("je sais coder"); "connaître" + noun for knowing a thing ("je connais Django").', [
        ('"I know how to code":', ['Je connais coder', 'Je sais coder', 'Je suis coder'], 1),
        ('"autonome" means:', ['independent', 'automatic', 'famous'], 0),
        ('"Je suis à l\'aise avec" means:', ['I am tired of', 'I am comfortable with', 'I am late with'], 1),
    ]),
    ('A2', 'Reporting a problem', 'Say what is broken and since when.', [
        ("Il y a un problème avec le serveur.", 'There is a problem with the server.', 'eel ya an pro-BLEM'),
        ("Je n'arrive pas à me connecter.", 'I cannot manage to log in.', 'zhuh na-REEV pa a muh ko-nek-TAY'),
        ("Le site affiche une erreur.", 'The site shows an error.', 'a-FEESH ewn ay-RUR'),
        ('Ça a commencé ce matin.', 'It started this morning.', 'sa a ko-mon-SAY suh ma-TAN'),
        ('Je suis en train de vérifier.', 'I am checking right now.', 'zhuh swee zon TRAN duh vay-ree-fee-AY'),
        ("C'est réglé.", 'It is fixed.', 'say ray-GLAY'),
    ], '"être en train de" + verb means doing it right now: "Je suis en train de tester".', [
        ('"C\'est réglé" means:', ['It is broken', 'It is fixed', 'It is late'], 1),
        ('"Je suis en train de vérifier" means:', ['I am on the train', 'I am checking right now', 'I will check tomorrow'], 1),
        ('"There is a problem":', ['Il y a un problème', 'Il est un problème', 'Il a un problème'], 0),
    ]),
    ('A2', 'On the phone and on video calls', 'Open, hold and close a call.', [
        ('Allô, Nicodemus à l\'appareil.', 'Hello, Nicodemus speaking.', 'a-LO, a la-pa-RAY'),
        ('Je vous entends très mal.', 'I can hardly hear you.', 'zhuh voo zon-TON tray MAL'),
        ('La connexion est mauvaise.', 'The connection is bad.', 'la ko-nek-SYON ay mo-VEZ'),
        ('Pouvez-vous patienter un instant ?', 'Can you hold on a moment?', 'pa-syon-TAY an nans-TON'),
        ('Je vous rappelle tout de suite.', 'I will call you right back.', 'toot SWEET'),
        ('Merci pour votre temps.', 'Thank you for your time.', 'poor votr TON'),
    ], '"tout de suite" means "right away". "à tout à l\'heure" means "see you later today".', [
        ('"tout de suite" means:', ['later', 'right away', 'all the time'], 1),
        ('"The connection is bad":', ['La connexion est mauvaise', 'La connexion est mal', 'La connexion est pire'], 0),
        ('"patienter" means:', ['to be ill', 'to wait', 'to pay'], 1),
    ]),
    ('A2', 'Comparing and giving your opinion', 'Say what you think, and why.', [
        ('Je pense que cette solution est meilleure.', 'I think this solution is better.', 'may-YUR'),
        ("À mon avis, c'est plus simple.", 'In my opinion, it is simpler.', 'a mon na-VEE'),
        ("C'est moins cher mais plus lent.", 'It is cheaper but slower.', 'mwan SHAIR may plew LON'),
        ('Je préfère commencer petit.', 'I prefer to start small.', 'zhuh pray-FAIR'),
        ('Il vaut mieux tester avant.', 'It is better to test first.', 'eel vo MYUH'),
        ('Ça dépend du budget.', 'It depends on the budget.', 'sa day-PON'),
    ], 'plus ... que (more than), moins ... que (less than), aussi ... que (as ... as). "Bon" becomes "meilleur", "bien" becomes "mieux".', [
        ('"better solution":', ['plus bonne solution', 'meilleure solution', 'mieux solution'], 1),
        ('"À mon avis" means:', ['In my opinion', 'At my place', 'By my side'], 0),
        ('"moins cher" means:', ['more expensive', 'cheaper', 'very dear'], 1),
    ]),
    ('A2', 'Deadlines and planning', 'Agree on dates and say when you are late.', [
        ('La date limite est vendredi.', 'The deadline is Friday.', 'la dat lee-MEET'),
        ("J'ai besoin de deux jours de plus.", 'I need two more days.', 'zhay buh-ZWAN'),
        ('Nous sommes en retard.', 'We are behind schedule.', 'on ruh-TAR'),
        ('Nous sommes en avance.', 'We are ahead of schedule.', 'on na-VONS'),
        ("C'est urgent ?", 'Is it urgent?', 'say tewr-ZHON'),
        ("Je le termine d'ici mercredi.", 'I will finish it by Wednesday.', 'dee-SEE mair-kruh-DEE'),
    ], '"avoir besoin de" means to need. "d\'ici" + a day means "by" that day.', [
        ('"en retard" means:', ['early', 'late', 'on time'], 1),
        ('"I need two days":', ["J'ai besoin de deux jours", 'Je suis besoin deux jours', 'Je besoin deux jours'], 0),
        ('"d\'ici mercredi" means:', ['since Wednesday', 'by Wednesday', 'every Wednesday'], 1),
    ]),
    ('A2', 'Checkpoint: a short stand-up', 'Put it together: yesterday, today, blockers.', [
        ("Hier, j'ai terminé l'API.", 'Yesterday I finished the API.', 'ee-YAIR zhay tair-mee-NAY'),
        ("Aujourd'hui, je travaille sur les tests.", 'Today I am working on the tests.', 'sewr lay TEST'),
        ("Je suis bloqué par un accès au serveur.", 'I am blocked by a server access.', 'blo-KAY'),
        ("J'ai besoin de l'aide de Marie.", "I need Marie's help.", 'duh LED'),
        ('Rien à signaler.', 'Nothing to report.', 'ree-AN a seen-ya-LAY'),
        ("C'est tout pour moi.", 'That is all from me.', 'say TOO poor MWA'),
    ], 'A stand-up in three lines: "Hier, j\'ai ...", "Aujourd\'hui, je ...", "Je suis bloqué par ...".', [
        ('"Rien à signaler" means:', ['Nothing to report', 'Nothing to sign', 'Nothing works'], 0),
        ('"Yesterday I finished":', ["Hier, j'ai terminé", 'Hier, je termine', 'Demain, je termine'], 0),
        ('"Je suis bloqué" means:', ['I am finished', 'I am blocked', 'I am late'], 1),
    ]),
    ('B1', 'Interview: tell me about yourself', 'Your two minute introduction in French.', [
        ('Je suis ingénieur en informatique, titulaire d\'un master.', "I am a computer engineer with a Master's degree.", 'tee-tew-LAIR'),
        ("J'ai trois ans d'expérience en développement web et en données.", 'I have three years of experience in web development and data.', 'on do-NAY'),
        ("J'ai conçu et déployé un système de gestion scolaire.", 'I designed and deployed a school management system.', 'day-plwa-YAY'),
        ('Actuellement, je gère les données de projets de recherche.', 'Currently I manage the data of research projects.', 'ak-tew-el-MON'),
        ('Je cherche un poste où je peux progresser.', 'I am looking for a role where I can grow.', 'zhuh SHAIRSH an POST'),
        ("C'est pourquoi votre offre m'intéresse.", 'That is why your offer interests me.', 'man-tay-RESS'),
    ], '"Actuellement" means "currently" (not "actually"). "Actually" is "en fait".', [
        ('"Actuellement" means:', ['Actually', 'Currently', 'Naturally'], 1),
        ('"un poste" is:', ['a post office', 'a job position', 'a computer'], 1),
        ('"titulaire d\'un master" means:', ["holding a Master's degree", "studying for a Master's", "teaching a Master's"], 0),
    ]),
    ('B1', 'Interview: strengths and weaknesses', 'Answer the two classic questions.', [
        ('Mon point fort, c\'est l\'autonomie.', 'My strength is independence.', 'pwan FOR'),
        ("Je vais au bout de ce que je commence.", 'I finish what I start.', 'o BOO'),
        ("J'explique clairement, car j'enseigne aussi.", 'I explain clearly, because I also teach.', 'klair-MON'),
        ('Mon point faible : j\'ai longtemps travaillé seul.', 'My weakness: I worked alone for a long time.', 'pwan FEBL'),
        ('Maintenant, je demande une relecture plus tôt.', 'Now I ask for a review earlier.', 'ruh-lek-TEWR'),
        ("J'y travaille chaque semaine.", 'I work on it every week.', 'zhee tra-VAI'),
    ], '"car" and "parce que" both mean "because". "car" is a little more formal and good in interviews.', [
        ('"Mon point fort" means:', ['My weakness', 'My strength', 'My opinion'], 1),
        ('"une relecture" is:', ['a lecture', 'a review', 'a meeting'], 1),
        ('"car" means:', ['but', 'because', 'so'], 1),
    ]),
    ('B1', 'Interview: why this company', 'Show interest and ask good questions.', [
        ('Votre produit résout un vrai problème.', 'Your product solves a real problem.', 'ray-ZOO an vray pro-BLEM'),
        ("J'aimerais contribuer à votre équipe.", 'I would like to contribute to your team.', 'zhem-RAY'),
        ('Quelles sont les priorités des trois premiers mois ?', 'What are the priorities of the first three months?', 'pree-o-ree-TAY'),
        ("Comment l'équipe est-elle organisée ?", 'How is the team organised?', 'or-ga-nee-ZAY'),
        ('Quelles sont les prochaines étapes ?', 'What are the next steps?', 'pro-SHEN zay-TAP'),
        ('Je suis disponible dès le mois prochain.', 'I am available from next month.', 'dees-po-NEEBL'),
    ], 'The conditional makes you polite: "j\'aimerais" (I would like), "je pourrais" (I could), "ce serait" (it would be).', [
        ('"les prochaines étapes" are:', ['the last stages', 'the next steps', 'the close friends'], 1),
        ('"J\'aimerais" means:', ['I loved', 'I would like', 'I will love'], 1),
        ('"disponible" means:', ['available', 'disposable', 'impossible'], 0),
    ]),
    ('B1', 'Salary and contract', 'Talk about money and terms without discomfort.', [
        ('Quelle est la fourchette de salaire ?', 'What is the salary range?', 'foor-SHET duh sa-LAIR'),
        ('Mes prétentions sont de 40 000 euros par an.', 'My expectations are 40,000 euros a year.', 'pray-ton-SYON'),
        ('Est-ce un CDI ou une mission freelance ?', 'Is it a permanent contract or a freelance job?', 'say-day-EE'),
        ("Le poste est-il en télétravail complet ?", 'Is the role fully remote?', 'tay-lay-tra-VAI'),
        ('Y a-t-il une période d\'essai ?', 'Is there a trial period?', 'pay-ree-OD day-SAY'),
        ('Je suis ouvert à la discussion.', 'I am open to discussion.', 'oo-VAIR'),
    ], 'CDI is a permanent contract, CDD a fixed term one. "télétravail" is remote work. "brut" is before tax, "net" after.', [
        ('"télétravail" is:', ['television work', 'remote work', 'phone support'], 1),
        ('"un CDI" is:', ['a permanent contract', 'an internship', 'a fixed term contract'], 0),
        ('"la fourchette de salaire" is:', ['the salary range', 'the pay slip', 'the bonus'], 0),
    ]),
    ('B1', 'Relocation and visa', 'Talk about moving abroad for a job.', [
        ("Je suis prêt à m'installer en France.", 'I am ready to move to France.', 'mans-ta-LAY'),
        ("J'aurai besoin d'un visa de travail.", 'I will need a work visa.', 'zho-RAY'),
        ("L'entreprise prend-elle en charge le déménagement ?", 'Does the company cover the move?', 'day-may-nazh-MON'),
        ('Combien de temps prend la procédure ?', 'How long does the process take?', 'pro-say-DEWR'),
        ('Je cherche un logement près du bureau.', 'I am looking for housing near the office.', 'lozh-MON'),
        ("J'ai passé l'IELTS et j'apprends le français.", 'I took the IELTS and I am learning French.', ''),
    ], '"prendre en charge" means to cover or pay for. "le Passeport Talent" is the French visa for skilled workers.', [
        ('"le déménagement" is:', ['the household', 'the move', 'the management'], 1),
        ('"prendre en charge" means:', ['to charge a fee', 'to cover the cost', 'to take a loan'], 1),
        ('"un logement" is:', ['a login', 'housing', 'a logo'], 1),
    ]),
    ('B1', 'Explaining a technical choice', 'Say why you chose one tool over another.', [
        ("J'ai choisi PostgreSQL pour sa fiabilité.", 'I chose PostgreSQL for its reliability.', 'fya-bee-lee-TAY'),
        ('Cette approche est plus facile à maintenir.', 'This approach is easier to maintain.', 'man-tuh-NEER'),
        ("L'inconvénient, c'est le temps de mise en place.", 'The downside is the setup time.', 'an-kon-vay-NYON'),
        ("L'avantage principal est la rapidité.", 'The main advantage is speed.', 'ra-pee-dee-TAY'),
        ("Nous avons mesuré avant de décider.", 'We measured before deciding.', 'muh-zew-RAY'),
        ('En résumé, le risque est faible.', 'In short, the risk is low.', 'on ray-zew-MAY'),
    ], 'Structure an explanation: "D\'abord" (first), "ensuite" (then), "enfin" (finally), "en résumé" (in short).', [
        ('"L\'inconvénient" is:', ['the advantage', 'the downside', 'the invention'], 1),
        ('"fiabilité" means:', ['reliability', 'weakness', 'speed'], 0),
        ('"ensuite" means:', ['first', 'then', 'never'], 1),
    ]),
    ('B1', 'Feedback and code review', 'Give and take remarks politely.', [
        ('Bon travail, c\'est très clair.', 'Good work, it is very clear.', 'bon tra-VAI'),
        ("J'ai une petite remarque sur cette fonction.", 'I have a small remark on this function.', 'ruh-MARK'),
        ('On pourrait simplifier cette partie.', 'We could simplify this part.', 'san-plee-fee-AY'),
        ("Tu as raison, je corrige.", 'You are right, I will fix it.', ''),
        ('Peux-tu ajouter un test ?', 'Can you add a test?', 'a-zhoo-TAY'),
        ('Merci pour ton retour.', 'Thank you for your feedback.', 'ruh-TOOR'),
    ], 'Teammates usually say "tu". "un retour" is feedback. "On pourrait" (we could) is the gentle way to suggest a change.', [
        ('"un retour" (at work) is:', ['a return ticket', 'feedback', 'a delay'], 1),
        ('The gentle way to suggest a change:', ['Il faut changer', 'On pourrait changer', 'Change ça'], 1),
        ('"ajouter" means:', ['to adjust', 'to add', 'to judge'], 1),
    ]),
    ('B1', 'Writing a status update', 'A short written report your manager can read fast.', [
        ("Voici l'avancement du projet.", 'Here is the progress of the project.', 'la-vons-MON'),
        ('Terminé : la migration des données.', 'Done: the data migration.', ''),
        ('En cours : les tests de performance.', 'In progress: the performance tests.', 'on KOOR'),
        ('À venir : la mise en production.', 'Coming next: the release to production.', 'meez on pro-dewk-SYON'),
        ('Point de blocage : en attente de validation.', 'Blocker: waiting for approval.', 'va-lee-da-SYON'),
        ("N'hésitez pas à me contacter.", 'Do not hesitate to contact me.', 'nay-zee-TAY pa'),
    ], 'Three headings carry any update: "Terminé", "En cours", "À venir".', [
        ('"En cours" means:', ['In progress', 'In class', 'Done'], 0),
        ('"la mise en production" is:', ['the release to production', 'the product price', 'the factory'], 0),
        ('"en attente de" means:', ['paying attention to', 'waiting for', 'instead of'], 1),
    ]),
    ('B1', 'Small talk with colleagues', 'The friendly minutes before a meeting starts.', [
        ('Vous avez passé un bon week-end ?', 'Did you have a good weekend?', ''),
        ('Il fait quel temps chez vous ?', 'What is the weather like where you are?', 'kel TON'),
        ('Ici, c\'est la saison des pluies.', 'Here it is the rainy season.', 'say-ZON day PLWEE'),
        ('Vous êtes déjà venu en Afrique ?', 'Have you ever been to Africa?', 'day-ZHA vuh-NEW'),
        ('Bon courage pour la suite !', 'Good luck with the rest!', 'bon koo-RAZH'),
        ('Bonne fin de journée.', 'Enjoy the rest of your day.', 'bun fan duh zhoor-NAY'),
    ], '"Bon courage" is said all the time at work: it wishes someone strength for the task ahead.', [
        ('"Bon courage" is said to:', ['wish someone strength for a task', 'say goodbye for ever', 'ask for help'], 0),
        ('"Il fait quel temps ?" asks about:', ['the time', 'the weather', 'the date'], 1),
        ('"déjà" means:', ['already or ever', 'never', 'again'], 0),
    ]),
    ('B1', 'Final checkpoint: a mock interview', 'Answer five real interview questions aloud in French.', [
        ('Parlez-moi de vous.', 'Tell me about yourself.', ''),
        ('Pourquoi voulez-vous ce poste ?', 'Why do you want this job?', ''),
        ('Parlez-moi d\'un projet dont vous êtes fier.', 'Tell me about a project you are proud of.', 'don voo zet FYAIR'),
        ('Comment gérez-vous la pression ?', 'How do you handle pressure?', 'la pray-SYON'),
        ('Avez-vous des questions ?', 'Do you have any questions?', ''),
        ('Merci, j\'ai été ravi d\'échanger avec vous.', 'Thank you, I was delighted to talk with you.', 'ra-VEE day-shon-ZHAY'),
    ], 'Say each answer aloud for one minute using lessons 21 to 23. Record yourself once and listen.', [
        ('"dont vous êtes fier" means:', ['that you are proud of', 'that you are afraid of', 'that you finished'], 0),
        ('"Comment gérez-vous la pression ?" asks:', ['How do you handle pressure?', 'How do you print?', 'How do you manage the press?'], 0),
        ('"ravi" means:', ['tired', 'delighted', 'ready'], 1),
    ]),
]


def load_lessons():
    """Create the lessons that are not in the table yet, and refresh the text of the others."""
    made = 0
    for number, (level, title, goal, phrases, rule, quiz) in enumerate(LESSONS, start=1):
        content = {
            'phrases': [{'fr': fr, 'en': en, 'say': say} for fr, en, say in phrases],
            'rule': rule,
            'quiz': [{'q': q, 'options': options, 'answer': answer} for q, options, answer in quiz],
        }
        _lesson, created = FrenchLesson.objects.update_or_create(
            number=number, defaults={'level': level, 'title': title, 'goal': goal, 'content': content})
        made += int(created)
    return made


def next_lesson():
    """The first lesson not yet passed."""
    return FrenchLesson.objects.filter(done_at__isnull=True).order_by('number').first()


def mark_quiz(lesson, answers):
    """Check the owner's quiz answers ([index, ...]). Passing is two of three."""
    quiz = lesson.content.get('quiz') or []
    right = sum(1 for item, given in zip(quiz, answers) if given == item['answer'])
    percent = round(100 * right / len(quiz)) if quiz else 100
    lesson.tries += 1
    lesson.quiz_score = percent
    passed = right >= max(1, len(quiz) - 1)
    if passed and not lesson.done_at:
        lesson.done_at = timezone.now()
    lesson.save(update_fields=['tries', 'quiz_score', 'done_at'])
    return {'right': right, 'of': len(quiz), 'percent': percent, 'passed': passed,
            'correct': [item['answer'] for item in quiz]}
