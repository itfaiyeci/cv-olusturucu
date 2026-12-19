# -*- coding: utf-8 -*-
"""Gorunum testi (#52) icin 11 dilde yerellestirilmis HAYALI CV icerigi. Tuğla 1/3 (19.12).
Kisiler, sirketler, okullar, telefonlar uydurmadir; e-posta/baglantilar example.com (ayrilmis alan adi).
Her bolumde 5 kayit. Senaryolar (kurucu duzeni, mobilcv-veri #52 yorumu):
  tam(dil, n=5)     : her bolumde n kayit (senaryo 3; senaryo 1 "tam dolu" ayarlamasi n ve kisaltmayla tugla 2'de)
  zorunlu(dil)      : yalniz zorunlular + Diller (senaryo 2). Zorunlular kodda data-required olanlar:
                      ad, telefon, e-posta, Hakkimda, Egitim (okul) VE Is Deneyimi (unvan + sirket) - bkz. KAPSAM_NOTU.
  foto()            : cizim avatar (gercek kisi degil), PNG data URL
Tarih ve telefonlar sitenin kendi bicimindedir (ipucu metni: '2019 - heute', ja '2019/04-', tr '555 123 4567'); yerel dogal bicimler
(de '04/2021 – heute', ja '2021年4月') sitede bozuldugu icin burada KULLANILMADI -> ayri bulgu (mobilcv-veri issue, 19.12).
Ana dili konusan kontrolu YOK (tr disinda); dil bilgisi Claude'un yazimidir.
pt = Portekiz yazimi (sitenin pt arayuzu pt-PT). ar = BAE (Korfez). zh = Cin anakarasi, basitlestirilmis. Rirekisho (rkState) bu dosyada yok: tugla 2.
"""
import base64, io

KAPSAM_NOTU = ("Kodda data-required: fullname, phone, email, about, education-institution, item-title + experience-company (Is Deneyimi). "
               "Kurucu listesinde Is Deneyimi yok; zorunlu() iki secenegi de verir: deneyimli=True/False.")

# (unvan, sirket, sure, aciklama) | (okul, tarih) | (proje, teknoloji, tarih, aciklama, baglanti) | (kurs, kurum, tarih)
# | yetenek | (referans, gorev, telefon) | (dil, seviye)
V = {
'tr': dict(
    ad='Ayşe Yılmaz', meslek='Makine Mühendisi', tel='532 123 4567', eposta='ayse.yilmaz@example.com', adres='Çankaya, Ankara',
    dogum='14.03.1992', ehliyet='B', linkedin='linkedin.com/in/ornek-ayse', github='',
    hakkimda='Otomotiv yan sanayisinde 8 yıllık deneyime sahip makine mühendisiyim. Kalıp tasarımı, üretim planlama ve maliyet azaltma projelerinde ekip yönettim; yalın üretim araçlarını sahada uyguladım.',
    deneyim=[('Üretim Mühendisi', 'Örnek Otomotiv A.Ş.', '2021 - Halen', 'Pres hattında çevrim süresini %12 kısaltan iyileştirme projesini yürüttüm; 14 kişilik vardiya ekibini koordine ettim.'),
             ('Kalıp Tasarım Mühendisi', 'Deneme Kalıp San. Ltd. Şti.', '2018-2021', 'Sac şekillendirme kalıplarının SolidWorks ile tasarımını ve deneme basımlarını yaptım.'),
             ('Planlama Uzmanı', 'Taslak Metal A.Ş.', '2016-2018', 'Haftalık üretim planlarını ERP üzerinden hazırladım, stok devir hızını artırdım.'),
             ('Ar-Ge Stajyeri', 'Örnek Enerji A.Ş.', '2015', 'Isı değiştirici test düzeneğinde ölçüm ve raporlama yaptım.'),
             ('Üretim Stajyeri', 'Deneme Makine Ltd. Şti.', '2014', 'CNC tezgâh programlarının kontrolüne ve kalite kayıtlarına destek verdim.')],
    egitim=[('Orta Anadolu Üniversitesi – Makine Mühendisliği (Yüksek Lisans)', '2017-2019'),
            ('Orta Anadolu Üniversitesi – Makine Mühendisliği (Lisans)', '2010-2015'),
            ('Erasmus – Örnek Teknik Üniversitesi, Almanya', '2013-2014'),
            ('Çankaya Anadolu Lisesi', '2006-2010'),
            ('Ankara Açık Öğretim – İşletme (Ön Lisans)', '2019-2021')],
    proje=[('Hat Dengeleme', 'Excel, Minitab', '2023', 'Montaj hattında darboğaz analizi ve yeniden dengeleme.', 'example.com/proje1'),
           ('Kalıp Ömrü Takibi', 'Python, SQL', '2022', 'Kalıp vuruş sayılarını izleyen basit bir pano.', 'example.com/proje2'),
           ('Enerji Tasarrufu', 'Ölçüm cihazları', '2021', 'Basınçlı hava kaçaklarının tespiti ve giderilmesi.', ''),
           ('5S Yaygınlaştırma', 'Yalın üretim', '2020', 'Üç atölyede 5S denetim düzeni kurulması.', ''),
           ('Bitirme Projesi', 'ANSYS', '2015', 'Kompozit bir parçanın sonlu elemanlar analizi.', '')],
    kurs=[('Yalın Altı Sigma Yeşil Kuşak', 'Örnek Eğitim Merkezi', '2022'), ('İleri SolidWorks', 'Deneme Akademi', '2019'),
          ('İş Sağlığı ve Güvenliği', 'Örnek Danışmanlık', '2018'), ('Proje Yönetimi Temelleri', 'Taslak Enstitü', '2017'), ('İngilizce Teknik Yazışma', 'Örnek Dil Okulu', '2016')],
    yetenek=['SolidWorks', 'AutoCAD', 'Yalın üretim', 'SAP PP', 'Ekip yönetimi'],
    referans=[('Mehmet Demir', 'Fabrika Müdürü, Örnek Otomotiv', '532 765 4321'), ('Zeynep Kaya', 'Kalite Müdürü, Deneme Kalıp', '533 222 1100'),
              ('Ali Şahin', 'Planlama Şefi, Taslak Metal', '542 333 4455'), ('Elif Arslan', 'Ar-Ge Müdürü, Örnek Enerji', '505 444 5566'), ('Prof. Dr. Can Öztürk', 'Danışman, Orta Anadolu Üniv.', '312 555 6677')],
    dil=[('Türkçe', 'Anadil'), ('İngilizce', 'İleri'), ('Almanca', 'Orta'), ('Fransızca', 'Başlangıç'), ('Arapça', 'Başlangıç')]),
'en': dict(
    ad='Emma Carter', meslek='Marketing Manager', tel='(555) 014-2387', eposta='emma.carter@example.com', adres='Columbus, OH',
    dogum='', ehliyet='', linkedin='linkedin.com/in/example-emma', github='',
    hakkimda='Marketing manager with 9 years of experience in B2B software. I lead campaigns from research to launch, manage budgets and small teams, and use data to decide where to invest next.',
    deneyim=[('Marketing Manager', 'Sample Software Inc.', '2021 - Present', 'Led a team of 5; rebuilt the lead funnel and cut cost per qualified lead by 18%.'),
             ('Senior Marketing Specialist', 'Example Analytics LLC', '2018-2021', 'Planned and ran product launch campaigns across email, search and events.'),
             ('Content Marketing Specialist', 'Demo Retail Group', '2016-2018', 'Wrote and edited blog posts, case studies and newsletters for 40,000 subscribers.'),
             ('Marketing Coordinator', 'Placeholder Media', '2015-2016', 'Coordinated trade show logistics and tracked campaign budgets.'),
             ('Marketing Intern', 'Sample Nonprofit', '2014', 'Supported social media scheduling and donor event promotion.')],
    egitim=[('Midwest State University – MBA, Marketing', '2019-2021'), ('Midwest State University – B.A., Communication', '2011-2015'),
            ('Study abroad – Sample University, Dublin', '2013'), ('Lakeview High School', '2007-2011'), ('Online – Data Analytics Certificate Program', '2020')],
    proje=[('Website Redesign', 'WordPress, GA4', '2023', 'Led the redesign of the company website and its conversion tracking.', 'example.com/web'),
           ('Account-Based Pilot', 'HubSpot', '2022', 'Pilot program for 30 target accounts with sales.', ''),
           ('Customer Survey', 'Qualtrics', '2021', 'Annual survey of 1,200 customers and summary report.', ''),
           ('Podcast Launch', 'Audio production', '2019', 'Planned and hosted a 20-episode industry podcast.', 'example.com/pod'),
           ('Brand Guidelines', 'Figma', '2018', 'Wrote the first brand and tone of voice guide.', '')],
    kurs=[('Google Analytics Certification', 'Google', '2023'), ('HubSpot Inbound Marketing', 'HubSpot Academy', '2022'), ('Negotiation Skills', 'Sample Training Co.', '2021'),
          ('SQL for Marketers', 'Example Online School', '2020'), ('Copywriting Essentials', 'Demo Writers Guild', '2017')],
    yetenek=['Campaign planning', 'HubSpot', 'Google Analytics', 'Budget management', 'Copywriting'],
    referans=[('Michael Brown', 'VP Marketing, Sample Software', '(555) 018-4410'), ('Sarah Johnson', 'Director, Example Analytics', '(555) 017-2290'),
              ('David Lee', 'Head of Content, Demo Retail', '(555) 016-7731'), ('Laura Wilson', 'Events Lead, Placeholder Media', '(555) 015-0098'), ('James Miller', 'Professor, Midwest State', '(555) 019-3321')],
    dil=[('English', 'Native'), ('Spanish', 'Intermediate'), ('French', 'Basic'), ('German', 'Basic'), ('American Sign Language', 'Basic')]),
'de': dict(
    ad='Anna Schmidt', meslek='Elektronikerin für Betriebstechnik', tel='+49 151 23456789', eposta='anna.schmidt@example.com', adres='Stuttgart',
    dogum='02.07.1994', ehliyet='B', linkedin='linkedin.com/in/beispiel-anna', github='',
    hakkimda='Elektronikerin für Betriebstechnik mit 7 Jahren Erfahrung in Instandhaltung und Inbetriebnahme von Produktionsanlagen. Ich arbeite sorgfältig, behalte auch im Schichtbetrieb den Überblick und bilde gern Auszubildende aus.',
    deneyim=[('Elektronikerin Instandhaltung', 'Beispiel Maschinenbau GmbH', '2021 - heute', 'Fehlersuche an SPS-gesteuerten Anlagen (Siemens S7); Senkung der Stillstandszeiten um 15 %.'),
             ('Inbetriebnahmetechnikerin', 'Muster Automation AG', '2018-2021', 'Inbetriebnahme von Schaltschränken bei Kunden in Deutschland und Österreich.'),
             ('Elektronikerin', 'Probe Elektro GmbH', '2017-2018', 'Installation und Prüfung von Niederspannungsanlagen nach DIN VDE 0100.'),
             ('Auszubildende', 'Beispiel Maschinenbau GmbH', '2013-2017', 'Ausbildung zur Elektronikerin für Betriebstechnik, Abschluss mit gut.'),
             ('Praktikantin', 'Muster Stadtwerke', '2012', 'Unterstützung bei der Wartung von Pumpstationen.')],
    egitim=[('Technikerschule Musterstadt – Staatlich geprüfte Technikerin Elektrotechnik (berufsbegleitend)', '2019-2023'),
            ('Berufsschule Beispielstadt – Elektronikerin für Betriebstechnik', '2013-2017'), ('Realschule am Beispielweg – Mittlere Reife', '2007-2013'),
            ('IHK – Ausbildereignungsprüfung (AEVO)', '2022'), ('Volkshochschule – Englisch B2', '2020')],
    proje=[('Umrüstung auf LED-Hallenbeleuchtung', 'DALI, KNX', '2023', 'Planung und Umsetzung für 3 Hallen, 40 % weniger Stromverbrauch.', ''),
           ('Energiemonitoring', 'Siemens S7, WinCC', '2022', 'Erfassung der Verbrauchsdaten aller Hauptverteilungen.', 'example.com/energie'),
           ('Notstromkonzept', 'USV', '2021', 'Konzept und Prüfung der Notstromversorgung des Serverraums.', ''),
           ('Prüfprotokolle digital', 'Tablet, Excel', '2020', 'Umstellung der DGUV-V3-Prüfprotokolle auf digitale Formulare.', ''),
           ('Abschlussprojekt Technikerschule', 'TIA Portal', '2023', 'Steuerung einer Förderstrecke mit Sicherheitsfunktionen.', '')],
    kurs=[('Elektrofachkraft für Prüfungen DGUV V3', 'Beispiel Akademie', '2022'), ('TIA Portal Aufbaukurs', 'Muster Schulungszentrum', '2021'),
          ('Arbeiten unter Spannung (AuS)', 'Probe Institut', '2020'), ('Erste Hilfe im Betrieb', 'Muster Hilfsdienst', '2023'), ('Staplerschein', 'Beispiel Logistikschule', '2018')],
    yetenek=['SPS Siemens S7', 'TIA Portal', 'DIN VDE 0100', 'Schaltplanlesen', 'Fehleranalyse'],
    referans=[('Thomas Müller', 'Leiter Instandhaltung, Beispiel Maschinenbau', '+49 711 1234567'), ('Julia Fischer', 'Projektleiterin, Muster Automation', '+49 89 7654321'),
              ('Stefan Wagner', 'Meister, Probe Elektro', '+49 621 2233445'), ('Katrin Becker', 'Ausbildungsleiterin, Beispiel Maschinenbau', '+49 711 5566778'), ('Michael Hoffmann', 'Fachlehrer, Technikerschule', '+49 711 9988776')],
    dil=[('Deutsch', 'Muttersprache'), ('Englisch', 'Gut'), ('Französisch', 'Grundkenntnisse'), ('Türkisch', 'Grundkenntnisse'), ('Italienisch', 'Grundkenntnisse')]),
'fr': dict(
    ad='Camille Martin', meslek='Comptable', tel='06 12 34 56 78', eposta='camille.martin@example.com', adres='Lyon',
    dogum='', ehliyet='Permis B', linkedin='linkedin.com/in/exemple-camille', github='',
    hakkimda="Comptable avec 8 ans d'expérience en cabinet et en entreprise. Je prends en charge la tenue des comptes jusqu'au bilan, les déclarations fiscales et la relation avec les commissaires aux comptes.",
    deneyim=[('Comptable unique', 'Exemple Distribution SAS', "2021 - aujourd'hui", 'Tenue complète de la comptabilité, clôtures mensuelles et préparation du bilan annuel.'),
             ('Collaboratrice comptable', 'Cabinet Fictif & Associés', '2017-2021', "Suivi d'un portefeuille de 45 dossiers clients (TPE et PME), déclarations de TVA et liasses fiscales."),
             ('Assistante comptable', 'Modèle Industrie SA', '2015-2017', 'Saisie des factures fournisseurs, rapprochements bancaires et relances clients.'),
             ('Alternante en comptabilité', 'Cabinet Fictif & Associés', '2013-2015', 'Préparation des déclarations sociales et aide aux révisions de fin d\'année.'),
             ('Stagiaire', 'Exemple Banque Régionale', '2012', 'Contrôle de pièces justificatives et classement.')],
    egitim=[('Institut Exemple – DSCG (Diplôme supérieur de comptabilité et de gestion)', '2017-2019'), ('Lycée Fictif – DCG en alternance', '2013-2016'),
            ('IUT Modèle – BUT Gestion des entreprises', '2011-2013'), ('Lycée Exemple – Baccalauréat STMG', '2008-2011'), ('CNAM – Module fiscalité internationale', '2022')],
    proje=[('Dématérialisation des factures', 'Logiciel de GED', '2023', 'Mise en place de la réception numérique des factures fournisseurs.', ''),
           ('Tableau de bord trésorerie', 'Excel, Power BI', '2022', 'Prévision de trésorerie à 13 semaines pour la direction.', 'example.com/tresorerie'),
           ('Migration logiciel comptable', 'Sage, Cegid', '2021', 'Reprise des données et formation de deux collègues.', ''),
           ('Procédure de clôture', 'Documentation', '2020', 'Rédaction de la procédure de clôture mensuelle.', ''),
           ('Mémoire DSCG', 'Recherche', '2019', 'Le contrôle interne dans les PME de distribution.', '')],
    kurs=[('Facturation électronique 2026', 'Exemple Formation', '2024'), ('Power BI pour la finance', 'Modèle Académie', '2022'), ('Paie et déclarations sociales', 'Fictif Institut', '2020'),
          ('Excel avancé', 'Exemple Formation', '2018'), ('Anglais des affaires', 'École Modèle de langues', '2016')],
    yetenek=['Clôture et bilan', 'TVA et liasse fiscale', 'Sage 100', 'Excel avancé', 'Rigueur'],
    referans=[('Pierre Dubois', 'Directeur financier, Exemple Distribution', '04 72 00 11 22'), ('Sophie Bernard', 'Expert-comptable, Cabinet Fictif', '04 78 33 44 55'),
              ('Nicolas Petit', 'Responsable comptable, Modèle Industrie', '04 37 66 77 88'), ('Isabelle Durand', 'Tutrice d\'alternance, Cabinet Fictif', '04 78 99 00 11'), ('Marc Leroy', 'Enseignant, Institut Exemple', '04 72 22 33 44')],
    dil=[('Français', 'Langue maternelle'), ('Anglais', 'Courant'), ('Espagnol', 'Intermédiaire'), ('Italien', 'Notions'), ('Allemand', 'Notions')]),
'es': dict(
    ad='Lucía García López', meslek='Enfermera', tel='612 345 678', eposta='lucia.garcia@example.com', adres='Valencia',
    dogum='', ehliyet='B', linkedin='linkedin.com/in/ejemplo-lucia', github='',
    hakkimda='Enfermera con 7 años de experiencia en hospitalización y urgencias. Trabajo bien en equipo, mantengo la calma bajo presión y doy importancia a la información clara al paciente y a su familia.',
    deneyim=[('Enfermera de urgencias', 'Hospital Ejemplo de Levante', '2021 - actualidad', 'Triaje, atención a pacientes críticos y coordinación con el equipo médico en turnos rotativos.'),
             ('Enfermera de hospitalización', 'Clínica Modelo Mediterráneo', '2018-2021', 'Planta de medicina interna de 30 camas; administración de tratamientos y registro en historia clínica.'),
             ('Enfermera de atención primaria', 'Centro de Salud Ficticio', '2017-2018', 'Consultas de crónicos, vacunación y curas.'),
             ('Enfermera (sustituciones de verano)', 'Hospital Ejemplo de Levante', '2016-2017', 'Coberturas en cirugía general y traumatología.'),
             ('Prácticas clínicas', 'Residencia Modelo', '2015', 'Cuidados a personas mayores y apoyo en la medicación.')],
    egitim=[('Universidad Ejemplo – Máster en Urgencias y Emergencias', '2019-2020'), ('Universidad Ejemplo – Grado en Enfermería', '2012-2016'),
            ('Erasmus – Universidad Modelo, Oporto', '2015'), ('IES Ficticio – Bachillerato de Ciencias', '2010-2012'), ('Escuela Oficial de Idiomas – Inglés B2', '2018')],
    proje=[('Protocolo de acogida', 'Calidad asistencial', '2023', 'Nuevo protocolo de acogida al paciente en urgencias.', ''),
           ('Prevención de caídas', 'Formación interna', '2022', 'Sesiones para el personal de planta y seguimiento de indicadores.', ''),
           ('Educación para la salud', 'Talleres', '2020', 'Talleres sobre diabetes para pacientes y familiares.', 'example.com/talleres'),
           ('Registro electrónico', 'Historia clínica', '2019', 'Apoyo a la implantación del nuevo registro de enfermería.', ''),
           ('Trabajo fin de grado', 'Investigación', '2016', 'Dolor postoperatorio y comunicación con el paciente.', '')],
    kurs=[('Soporte Vital Avanzado', 'Instituto Ejemplo de Formación', '2023'), ('Triaje Manchester', 'Sociedad Modelo de Urgencias', '2021'),
          ('Manejo de heridas crónicas', 'Centro Ficticio', '2020'), ('Prevención de riesgos laborales', 'Mutua Ejemplo', '2018'), ('Lengua de signos (nivel A1)', 'Asociación Modelo', '2017')],
    yetenek=['Triaje', 'Soporte vital', 'Curas y vendajes', 'Trabajo en equipo', 'Historia clínica electrónica'],
    referans=[('Carmen Ruiz', 'Supervisora de urgencias, Hospital Ejemplo', '963 000 111'), ('Javier Martínez', 'Médico adjunto, Hospital Ejemplo', '963 222 333'),
              ('Ana Sánchez', 'Supervisora de planta, Clínica Modelo', '961 444 555'), ('Pablo Fernández', 'Coordinador, Centro de Salud Ficticio', '962 666 777'), ('Elena Gómez', 'Profesora, Universidad Ejemplo', '963 888 999')],
    dil=[('Español', 'Nativo'), ('Valenciano', 'Nativo'), ('Inglés', 'Avanzado'), ('Portugués', 'Intermedio'), ('Francés', 'Básico')]),
'it': dict(
    ad='Giulia Rossi', meslek='Chef de cuisine', tel='345 123 4567', eposta='giulia.rossi@example.com', adres='Bologna',
    dogum='', ehliyet='B', linkedin='linkedin.com/in/esempio-giulia', github='',
    hakkimda='Chef con 10 anni di esperienza in ristoranti e hotel. Gestisco la brigata, il food cost e gli ordini ai fornitori; curo menu stagionali con prodotti del territorio e rispetto rigoroso dell\'HACCP.',
    deneyim=[('Chef de cuisine', 'Ristorante Esempio', '2021 - oggi', 'Gestione di una brigata di 8 persone; nuovo menu stagionale e food cost ridotto dal 34% al 29%.'),
             ('Sous-chef', 'Hotel Modello Bologna', '2017-2021', 'Organizzazione della linea per 150 coperti e dei banchetti.'),
             ('Capo partita primi', 'Trattoria Fittizia', '2014-2017', 'Pasta fresca fatta a mano e sughi della tradizione emiliana.'),
             ('Commis di cucina', 'Hotel Modello Rimini', '2012-2014', 'Stagioni estive; preparazioni di base e gestione del magazzino.'),
             ('Stage', 'Ristorante Esempio', '2011', 'Affiancamento alla pasticceria.')],
    egitim=[('IPSSAR Esempio – Diploma Enogastronomia e ospitalità alberghiera', '2007-2012'), ('Accademia Modello – Corso di alta cucina', '2015'),
            ('Scuola Fittizia di pasticceria – Corso professionale', '2018'), ('ITS Esempio – Food management', '2019-2020'), ('Erasmus+ – Stage a Lione', '2011')],
    proje=[('Menu a km 0', 'Fornitori locali', '2023', 'Menu con il 70% di prodotti della provincia.', ''),
           ('Riduzione sprechi', 'Gestione magazzino', '2022', 'Riutilizzo degli scarti e nuove ricette del giorno.', ''),
           ('Banchetti aziendali', 'Organizzazione', '2020', 'Eventi fino a 300 ospiti con menu dedicati.', 'example.com/eventi'),
           ('Corso di cucina per clienti', 'Formazione', '2019', 'Lezioni mensili di pasta fresca.', ''),
           ('Manuale HACCP interno', 'Documentazione', '2018', 'Aggiornamento delle procedure di autocontrollo.', '')],
    kurs=[('HACCP – Responsabile', 'Ente Esempio di formazione', '2023'), ('Cucina senza glutine', 'Associazione Modello', '2021'), ('Food cost e gestione', 'Accademia Fittizia', '2019'),
          ('Sicurezza sul lavoro', 'Ente Esempio', '2018'), ('Inglese per la ristorazione', 'Scuola Modello', '2016')],
    yetenek=['Pasta fresca', 'Gestione brigata', 'Food cost', 'HACCP', 'Menu stagionali'],
    referans=[('Marco Bianchi', 'Titolare, Ristorante Esempio', '051 123 4567'), ('Francesca Romano', 'F&B Manager, Hotel Modello', '051 765 4321'),
              ('Luca Colombo', 'Executive chef, Hotel Modello', '0541 223 344'), ('Sara Ricci', 'Titolare, Trattoria Fittizia', '051 556 677'), ('Paolo Greco', 'Docente, IPSSAR Esempio', '051 998 877')],
    dil=[('Italiano', 'Madrelingua'), ('Inglese', 'B2'), ('Francese', 'B1'), ('Spagnolo', 'A2'), ('Tedesco', 'A1')]),
'pt': dict(
    ad='Inês Ferreira', meslek='Técnica de Logística', tel='912 345 678', eposta='ines.ferreira@example.com', adres='Porto',
    dogum='', ehliyet='Carta B', linkedin='linkedin.com/in/exemplo-ines', github='',
    hakkimda='Técnica de logística com 6 anos de experiência em armazém e transportes. Organizo a receção e expedição, controlo inventários e trabalho com sistemas de gestão de armazém para reduzir erros e atrasos.',
    deneyim=[('Técnica de Logística', 'Exemplo Distribuição, Lda.', '2021 - atual', 'Planeamento de cargas e rotas para 12 viaturas; redução de entregas atrasadas em 20%.'),
             ('Coordenadora de Armazém', 'Modelo Retalho, S.A.', '2019-2021', 'Gestão de uma equipa de 6 operadores e do inventário rotativo.'),
             ('Administrativa de Logística', 'Fictícia Transportes, Lda.', '2018-2019', 'Emissão de guias de transporte e contacto com transitários.'),
             ('Operadora de Armazém', 'Modelo Retalho, S.A.', '2017-2018', 'Receção de mercadoria, arrumação e preparação de encomendas.'),
             ('Estágio curricular', 'Exemplo Porto de Leixões', '2016', 'Apoio ao controlo documental de contentores.')],
    egitim=[('Instituto Politécnico Exemplo – Licenciatura em Gestão Logística', '2013-2016'), ('Universidade Modelo – Pós-graduação em Supply Chain', '2020-2021'),
            ('Escola Secundária Fictícia – Ciências Socioeconómicas', '2010-2013'), ('Erasmus – Universidade Exemplo, Valência', '2015'), ('Curso de Inglês B2 – Escola Modelo', '2019')],
    proje=[('Implementação de WMS', 'SAP EWM', '2023', 'Apoio à migração do armazém para um novo sistema.', ''),
           ('Otimização de rotas', 'Excel, Power BI', '2022', 'Novo plano de rotas para a região Norte.', 'example.com/rotas'),
           ('Inventário rotativo', 'Leitores de código de barras', '2020', 'Contagens semanais em vez de inventário anual.', ''),
           ('Arrumação por rotação', 'Análise ABC', '2019', 'Reorganização das prateleiras por saída de produto.', ''),
           ('Projeto final de licenciatura', 'Investigação', '2016', 'Custos logísticos no comércio eletrónico.', '')],
    kurs=[('Lean Logistics', 'Centro Exemplo de Formação', '2023'), ('Condução de empilhadores', 'Escola Modelo', '2018'), ('Excel avançado', 'Formação Fictícia', '2021'),
          ('Segurança no armazém', 'Exemplo Seguros', '2019'), ('Incoterms 2020', 'Associação Modelo', '2020')],
    yetenek=['Gestão de armazém', 'SAP', 'Planeamento de rotas', 'Inventários', 'Excel avançado'],
    referans=[('João Silva', 'Diretor de Operações, Exemplo Distribuição', '22 123 4567'), ('Ana Costa', 'Gestora de Armazém, Modelo Retalho', '22 765 4321'),
              ('Rui Santos', 'Gerente, Fictícia Transportes', '22 223 3445'), ('Marta Oliveira', 'Supervisora, Modelo Retalho', '22 556 6778'), ('Pedro Sousa', 'Professor, Politécnico Exemplo', '22 998 8776')],
    dil=[('Português', 'Nativo'), ('Inglês', 'Avançado'), ('Espanhol', 'Intermédio'), ('Francês', 'Básico'), ('Alemão', 'Básico')]),
'ru': dict(
    ad='Анна Смирнова', meslek='Разработчик Python', tel='+7 912 345-67-89', eposta='anna.smirnova@example.com', adres='Екатеринбург',
    dogum='', ehliyet='', linkedin='', github='github.com/example-anna',
    hakkimda='Python-разработчик с опытом 6 лет. Пишу серверную часть веб-сервисов, проектирую API и базы данных, покрываю код тестами и помогаю младшим коллегам.',
    deneyim=[('Ведущий Python-разработчик', 'ООО «Пример Софт»', '2022 - н. в.', 'Разработка API на FastAPI для сервиса доставки; время ответа сокращено на 40%.'),
             ('Python-разработчик', 'АО «Образец Банк»', '2019-2022', 'Внутренние сервисы отчётности на Django и PostgreSQL.'),
             ('Младший разработчик', 'ООО «Тест Решения»', '2018-2019', 'Парсеры данных и автоматизация отчётов.'),
             ('Стажёр-разработчик', 'ООО «Пример Софт»', '2017-2018', 'Исправление ошибок и написание тестов.'),
             ('Лаборант', 'Уральский пример-университет', '2016-2017', 'Поддержка компьютерного класса кафедры.')],
    egitim=[('Уральский пример-университет – Прикладная информатика (магистратура)', '2017-2019'), ('Уральский пример-университет – Прикладная информатика (бакалавриат)', '2013-2017'),
            ('Школа №00 г. Екатеринбурга', '2003-2013'), ('Онлайн-курс – Анализ данных', '2020'), ('Летняя школа программирования «Образец»', '2015')],
    proje=[('Сервис уведомлений', 'Python, Redis, RabbitMQ', '2023', 'Отправка 2 млн уведомлений в сутки.', 'github.com/example-anna/notify'),
           ('Система отчётов', 'Django, PostgreSQL', '2021', 'Ежедневные отчёты для 300 сотрудников.', ''),
           ('Бот поддержки', 'aiogram', '2020', 'Телеграм-бот для ответов на частые вопросы.', 'github.com/example-anna/bot'),
           ('Открытая библиотека', 'Python', '2019', 'Небольшая библиотека для разбора адресов.', ''),
           ('Магистерская работа', 'Машинное обучение', '2019', 'Классификация обращений клиентов.', '')],
    kurs=[('Профессиональный Python', 'Учебный центр «Пример»', '2021'), ('Архитектура микросервисов', 'Онлайн-школа «Образец»', '2022'), ('PostgreSQL для разработчиков', 'Тест Академия', '2020'),
          ('Английский для IT', 'Языковая школа «Пример»', '2019'), ('Docker и Kubernetes', 'Учебный центр «Пример»', '2023')],
    yetenek=['Python', 'FastAPI', 'Django', 'PostgreSQL', 'Docker'],
    referans=[('Иван Петров', 'Технический директор, ООО «Пример Софт»', '+7 343 123-45-67'), ('Мария Иванова', 'Руководитель отдела, АО «Образец Банк»', '+7 343 765-43-21'),
              ('Сергей Кузнецов', 'Тимлид, ООО «Тест Решения»', '+7 343 222-33-44'), ('Ольга Попова', 'HR-менеджер, ООО «Пример Софт»', '+7 343 555-66-77'), ('Дмитрий Соколов', 'Доцент, Уральский пример-университет', '+7 343 888-99-00')],
    dil=[('Русский', 'Родной'), ('Английский', 'Свободный'), ('Немецкий', 'Базовый'), ('Испанский', 'Базовый'), ('Татарский', 'Базовый')]),
'ar': dict(
    ad='سارة أحمد', meslek='محاسبة', tel='+971 50 123 4567', eposta='sara.ahmed@example.com', adres='دبي، الإمارات',
    dogum='', ehliyet='', linkedin='linkedin.com/in/example-sara', github='',
    hakkimda='محاسبة بخبرة 7 سنوات في الشركات التجارية. أتولى إعداد القوائم المالية والإقرارات الضريبية ومتابعة الحسابات الدائنة والمدينة، وأعمل بدقة والتزام بالمواعيد.',
    deneyim=[('محاسبة أولى', 'شركة المثال التجارية', '2021 - حتى الآن', 'إعداد القوائم المالية الشهرية وتقليص مدة الإقفال من 10 أيام إلى 6 أيام.'),
             ('محاسبة', 'مجموعة النموذج للتجزئة', '2018-2021', 'متابعة الحسابات الدائنة لأكثر من 200 مورد وإعداد التسويات البنكية.'),
             ('محاسبة مساعدة', 'مكتب التجربة للتدقيق', '2017-2018', 'المساعدة في أعمال التدقيق وتجهيز أوراق العمل.'),
             ('موظفة حسابات', 'شركة المثال للخدمات', '2016-2017', 'إدخال الفواتير ومتابعة التحصيل.'),
             ('متدربة', 'بنك النموذج', '2015', 'تدريب صيفي في قسم العمليات.')],
    egitim=[('جامعة المثال – بكالوريوس المحاسبة', '2012-2016'), ('جامعة النموذج – ماجستير إدارة الأعمال', '2019-2021'),
            ('مدرسة التجربة الثانوية', '2009-2012'), ('برنامج الزمالة المهنية – الجزء الأول', '2022'), ('دورة اللغة الإنجليزية – معهد المثال', '2017')],
    proje=[('تطبيق ضريبة القيمة المضافة', 'نظام ERP', '2023', 'تحديث إعدادات الضريبة في النظام وتدريب الفريق.', ''),
           ('لوحة التدفق النقدي', 'Excel، Power BI', '2022', 'توقعات نقدية أسبوعية للإدارة.', 'example.com/cash'),
           ('أتمتة التسويات', 'Excel', '2020', 'قوالب تسوية بنكية تقلل الأخطاء اليدوية.', ''),
           ('دليل إجراءات الإقفال', 'توثيق', '2019', 'كتابة خطوات الإقفال الشهري.', ''),
           ('مشروع التخرج', 'بحث', '2016', 'الرقابة الداخلية في الشركات الصغيرة.', '')],
    kurs=[('المعايير الدولية لإعداد التقارير المالية', 'معهد المثال للتدريب', '2022'), ('ضريبة القيمة المضافة', 'مركز النموذج', '2021'), ('Power BI للماليين', 'أكاديمية التجربة', '2022'),
          ('Excel المتقدم', 'معهد المثال للتدريب', '2019'), ('مهارات التواصل', 'مركز النموذج', '2018')],
    yetenek=['القوائم المالية', 'ضريبة القيمة المضافة', 'SAP', 'Excel المتقدم', 'الدقة في العمل'],
    referans=[('محمد علي', 'المدير المالي، شركة المثال التجارية', '+971 4 123 4567'), ('فاطمة حسن', 'رئيسة الحسابات، مجموعة النموذج', '+971 4 765 4321'),
              ('خالد إبراهيم', 'شريك، مكتب التجربة للتدقيق', '+971 4 223 3445'), ('نورة سالم', 'مديرة، شركة المثال للخدمات', '+971 4 556 6778'), ('د. عمر يوسف', 'أستاذ، جامعة المثال', '+971 4 998 8776')],
    dil=[('العربية', 'اللغة الأم'), ('الإنجليزية', 'متقدم'), ('الفرنسية', 'متوسط'), ('الأردية', 'مبتدئ'), ('التركية', 'مبتدئ')]),
'zh': dict(
    ad='王丽', meslek='销售经理', tel='138 0013 8000', eposta='wangli@example.com', adres='上海市浦东新区',
    dogum='', ehliyet='', linkedin='', github='',
    hakkimda='销售经理，拥有8年工业设备销售经验。负责华东区域客户开发与维护，带领6人团队，善于沟通，能够独立完成从需求分析到合同签订的全过程。',
    deneyim=[('销售经理', '示例机械有限公司', '2021 - 至今', '负责华东区域销售，带领6人团队，年销售额增长25%。'),
             ('高级销售代表', '样本自动化科技有限公司', '2018-2021', '开发新客户40余家，负责重点客户的技术交流与报价。'),
             ('销售代表', '测试贸易有限公司', '2016-2018', '维护老客户，跟进订单和回款。'),
             ('销售助理', '示例机械有限公司', '2015-2016', '整理客户资料，协助准备投标文件。'),
             ('实习生', '样本咨询有限公司', '2014', '协助市场调研和数据整理。')],
    egitim=[('示例大学 – 市场营销（本科）', '2011-2015'), ('样本大学 – 工商管理硕士（在职）', '2019-2022'),
            ('测试高级中学', '2008-2011'), ('示例大学 – 交换学习（德国）', '2014'), ('在线课程 – 数据分析', '2020')],
    proje=[('重点客户管理', 'CRM', '2023', '建立重点客户分级与回访制度。', ''),
           ('经销商渠道拓展', '渠道管理', '2022', '新增江苏、浙江经销商8家。', ''),
           ('线上展会', '直播', '2020', '组织3场线上产品发布会。', 'example.com/expo'),
           ('报价流程优化', 'Excel', '2019', '统一报价模板，缩短报价时间。', ''),
           ('毕业论文', '市场研究', '2015', '工业品营销中的客户关系管理。', '')],
    kurs=[('大客户销售技巧', '示例培训中心', '2022'), ('商务谈判', '样本商学院', '2021'), ('CRM系统应用', '测试学院', '2020'),
          ('商务英语', '示例语言学校', '2018'), ('团队管理', '样本商学院', '2023')],
    yetenek=['客户开发', '商务谈判', '团队管理', 'CRM', '商务英语'],
    referans=[('张伟', '总经理，示例机械有限公司', '021-1234 5678'), ('李娜', '销售总监，样本自动化科技', '021-8765 4321'),
              ('刘洋', '经理，测试贸易有限公司', '021-2233 4455'), ('陈静', '人力资源经理，示例机械', '021-5566 7788'), ('赵强', '教授，示例大学', '021-9988 7766')],
    dil=[('中文', '母语'), ('英语', '流利'), ('日语', '初级'), ('德语', '初级'), ('粤语', '中级')]),
'ja': dict(
    ad='山田 花子', meslek='機械設計エンジニア', tel='090-1234-5678', eposta='hanako.yamada@example.com', adres='愛知県名古屋市',
    dogum='', ehliyet='普通自動車第一種運転免許', linkedin='', github='',
    hakkimda='機械設計エンジニアとして8年の経験があります。自動車部品の治具や生産設備の設計を担当し、3D CADによる設計から試作、量産立ち上げまで一貫して対応してきました。',
    deneyim=[('機械設計エンジニア', 'サンプル工業株式会社', '2021/04-', '生産設備の設計リーダーとして3名をまとめ、設備の段取り時間を30%短縮しました。'),
             ('設計担当', '見本精機株式会社', '2017/04-2021/03', '自動車部品用治具の設計と試作評価を担当しました。'),
             ('生産技術', 'テスト製作所株式会社', '2015/04-2017/03', '組立ラインの改善と作業標準書の作成を行いました。'),
             ('インターン', 'サンプル工業株式会社', '2014/08-2014/08', '設計部門で図面の修正を経験しました。'),
             ('アルバイト', '見本書店', '2011/04-2014/03', '接客と在庫管理を担当しました。')],
    egitim=[('見本大学大学院 工学研究科 機械工学専攻 修士課程', '2013/04-2015/03'), ('見本大学 工学部 機械工学科', '2009/04-2013/03'),
            ('サンプル高等学校', '2006/04-2009/03'), ('交換留学 – テスト工科大学（ドイツ）', '2012'), ('通信講座 – 品質管理', '2019')],
    proje=[('自動搬送装置の設計', 'SolidWorks', '2023', '工程間搬送を自動化し、作業者の負担を軽減しました。', ''),
           ('治具の共通化', '3D CAD', '2022', '治具部品を共通化し、コストを15%削減しました。', ''),
           ('設計標準の整備', 'Excel', '2020', '設計チェックリストを作成しました。', 'example.com/check'),
           ('試作評価の効率化', '3Dプリンター', '2019', '試作品の製作期間を短縮しました。', ''),
           ('修士研究', '有限要素解析', '2015', '軽量構造部材の強度評価。', '')],
    kurs=[('機械設計技術者3級', '日本機械設計工業会', '2018'), ('品質管理検定（QC検定）2級', '日本規格協会', '2019'), ('SolidWorks上級講座', 'サンプル研修センター', '2020'),
          ('TOEIC 750点', 'IIBC', '2021'), ('安全衛生教育', '見本協会', '2017')],
    yetenek=['SolidWorks', 'AutoCAD', '強度計算', '図面作成', '試作評価'],
    referans=[('鈴木 一郎', '設計部長、サンプル工業株式会社', '052-123-4567'), ('佐藤 美咲', '課長、見本精機株式会社', '052-765-4321'),
              ('高橋 健', '係長、テスト製作所株式会社', '052-223-3445'), ('田中 由美', '人事担当、サンプル工業', '052-556-6778'), ('伊藤 誠', '教授、見本大学', '052-998-8776')],
    dil=[('日本語', 'ネイティブ'), ('英語', 'ビジネス会話'), ('中国語', '初級'), ('ドイツ語', '初級'), ('韓国語', '初級')]),
}
DILLER = tuple(V)
# Sitenin bolum siniri (index.html MAX_*): referans 3, yetenek 10, digerleri 5. Senaryo 3 'her bolumde 5' referansta 3 olur.
SINIR = {'experience': 5, 'education': 5, 'projects': 5, 'courses': 5, 'skills': 10, 'references': 3, 'languages': 5}  # tr, en, de, fr, es, it, pt, ru, ar, zh, ja

def _kisisel(v, tam=True):
    p = {'fullname': v['ad'], 'phone': v['tel'], 'email': v['eposta']}
    if tam:
        p.update({'profession': v['meslek'], 'address': v['adres']})
        if v['dogum']: p['birth-date'] = v['dogum']
        if v['ehliyet']: p['driving-license'] = v['ehliyet']
    return p

def tam(dil, n=5, foto_ile=False):
    """Senaryo 3 (n=5) ve 'tam dolu' ayarlamasinin baslangici: her bolumde n kayit."""
    v = V[dil]
    d = {'personalInfo': _kisisel(v), 'about': v['hakkimda'],
         'experience': [dict(title=a, company=b, duration=c, description=e) for a, b, c, e in v['deneyim'][:n]],
         'education': [dict(institution=a, date=b) for a, b in v['egitim'][:n]],
         'projects': [dict(title=a, tech=b, date=c, description=e, link=f) for a, b, c, e, f in v['proje'][:n]],
         'courses': [dict(title=a, institution=b, date=c) for a, b, c in v['kurs'][:n]],
         'skills': list(v['yetenek'][:n]),
         'references': [dict(name=a, position=b, phone=c) for a, b, c in v['referans'][:min(n, SINIR['references'])]],
         'languages': [dict(name=a, level=b) for a, b in v['dil'][:n]],
         'socialMedia': {k: v[k] for k in ('linkedin', 'github') if v[k]}}
    if foto_ile: d['photo'] = foto()
    return d

def zorunlu(dil, deneyimli=True, foto_ile=False):
    """Senaryo 2: yalniz zorunlu alanlar + Diller. deneyimli: kodda data-required olan Is Deneyimi (unvan+sirket) eklensin mi."""
    v = V[dil]
    d = {'personalInfo': _kisisel(v, tam=False), 'about': v['hakkimda'], 'education': [dict(institution=v['egitim'][0][0], date='')],
         'experience': [], 'projects': [], 'courses': [], 'skills': [], 'references': [], 'socialMedia': {},
         'languages': [dict(name=a, level=b) for a, b in v['dil'][:2]]}
    if deneyimli: d['experience'] = [dict(title=v['deneyim'][0][0], company=v['deneyim'][0][1], duration='', description='')]
    if foto_ile: d['photo'] = foto()
    return d

_FOTO = None
def foto():
    """Cizim avatar (gercek kisi degil): 300x400 PNG, data URL. Pillow ile her seferinde ayni bayt."""
    global _FOTO
    if _FOTO is None:
        from PIL import Image, ImageDraw
        im = Image.new('RGB', (300, 400), (214, 222, 230)); dr = ImageDraw.Draw(im)
        dr.ellipse((95, 70, 205, 190), fill=(176, 150, 128)); dr.ellipse((40, 220, 260, 470), fill=(60, 82, 110))
        b = io.BytesIO(); im.save(b, 'PNG'); _FOTO = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
    return _FOTO

if __name__ == '__main__':
    for dl in DILLER:
        d = tam(dl); print(dl, {k: len(x) for k, x in d.items() if isinstance(x, list)})
