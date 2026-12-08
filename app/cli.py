import click
from flask import current_app
from app.extensions import db
from app.models import Assessment, AssessmentQuestion, EmployerProfile, Job, Skill, TalentProfile, User


LEGACY_CATEGORY_NAMES = {
    'Frontend Development': 'Technology & Digital',
    'Graphic Design': 'Creative Arts & Design',
    'Bookkeeping': 'Finance & Accounting',
}

SKILL_CATEGORY_OVERRIDES = {
    'Auto Mechanics': 'Automotive & Mechanics',
}

SKILLS = [
    ('Crop Production', 'Agriculture & Agribusiness'),
    ('Poultry Farming', 'Agriculture & Agribusiness'),
    ('Livestock Care', 'Agriculture & Agribusiness'),
    ('Farm Operations', 'Agriculture & Agribusiness'),
    ('Irrigation Management', 'Agriculture & Agribusiness'),
    ('Agro-processing', 'Agriculture & Agribusiness'),
    ('Soil Management', 'Agriculture & Agribusiness'),
    ('Fish Farming', 'Fisheries & Aquaculture'),
    ('Aquaculture Operations', 'Fisheries & Aquaculture'),
    ('Fishing Operations', 'Fisheries & Aquaculture'),
    ('Fish Processing', 'Fisheries & Aquaculture'),
    ('Hatchery Management', 'Fisheries & Aquaculture'),
    ('Cold-Chain Handling', 'Fisheries & Aquaculture'),
    ('Sustainable Forestry', 'Forestry & Timber'),
    ('Forest Conservation', 'Forestry & Timber'),
    ('Reforestation', 'Forestry & Timber'),
    ('Timber Processing', 'Forestry & Timber'),
    ('Sawmill Operations', 'Forestry & Timber'),
    ('Mining Operations', 'Mining & Extractives'),
    ('Quarry Operations', 'Mining & Extractives'),
    ('Mineral Processing', 'Mining & Extractives'),
    ('Mine Safety', 'Mining & Extractives'),
    ('Geological Sampling', 'Mining & Extractives'),
    ('Office Administration', 'Business & Administration'),
    ('Data Entry', 'Business & Administration'),
    ('Document Management', 'Business & Administration'),
    ('Project Coordination', 'Business & Administration'),
    ('Procurement', 'Business & Administration'),
    ('Records Management', 'Business & Administration'),
    ('Human Resources Administration', 'Business & Administration'),
    ('Masonry', 'Construction & Skilled Trades'),
    ('Carpentry', 'Construction & Skilled Trades'),
    ('Plumbing', 'Construction & Skilled Trades'),
    ('Electrical Installation', 'Construction & Skilled Trades'),
    ('Welding', 'Construction & Skilled Trades'),
    ('Building Maintenance', 'Construction & Skilled Trades'),
    ('Tile Setting', 'Construction & Skilled Trades'),
    ('Household Cleaning', 'Domestic & Home Services'),
    ('Laundry and Ironing', 'Domestic & Home Services'),
    ('Household Cooking', 'Domestic & Home Services'),
    ('Home Organization', 'Domestic & Home Services'),
    ('Household Support', 'Domestic & Home Services'),
    ('Babysitting', 'Childcare & Babysitting'),
    ('Infant Care', 'Childcare & Babysitting'),
    ('Child Safety', 'Childcare & Babysitting'),
    ('Child Development', 'Childcare & Babysitting'),
    ('Hairdressing', 'Beauty & Personal Care'),
    ('Braiding', 'Beauty & Personal Care'),
    ('Barbering', 'Beauty & Personal Care'),
    ('Makeup Artistry', 'Beauty & Personal Care'),
    ('Nail Care', 'Beauty & Personal Care'),
    ('Skincare', 'Beauty & Personal Care'),
    ('Professional Driving', 'Driving & Transport'),
    ('Defensive Driving', 'Driving & Transport'),
    ('Route Planning', 'Driving & Transport'),
    ('Delivery Driving', 'Driving & Transport'),
    ('Vehicle Inspection', 'Driving & Transport'),
    ('Auto Mechanics', 'Automotive & Mechanics'),
    ('Automotive Diagnostics', 'Automotive & Mechanics'),
    ('Engine Repair', 'Automotive & Mechanics'),
    ('Brake and Suspension Repair', 'Automotive & Mechanics'),
    ('Motorcycle Repair', 'Automotive & Mechanics'),
    ('Vehicle Maintenance', 'Automotive & Mechanics'),
    ('Figma', 'Creative Arts & Design'),
    ('Adobe Illustrator', 'Creative Arts & Design'),
    ('Photoshop', 'Creative Arts & Design'),
    ('Canva', 'Creative Arts & Design'),
    ('Branding', 'Creative Arts & Design'),
    ('Photography', 'Creative Arts & Design'),
    ('Video Editing', 'Creative Arts & Design'),
    ('Fashion Design', 'Creative Arts & Design'),
    ('Illustration', 'Creative Arts & Design'),
    ('Product Design', 'Creative Arts & Design'),
    ('Tutoring', 'Education & Training'),
    ('Lesson Planning', 'Education & Training'),
    ('Classroom Support', 'Education & Training'),
    ('Early Childhood Education', 'Education & Training'),
    ('Training Facilitation', 'Education & Training'),
    ('Curriculum Development', 'Education & Training'),
    ('Solar PV Installation', 'Energy, Environment & Utilities'),
    ('Energy Efficiency', 'Energy, Environment & Utilities'),
    ('Waste Management', 'Energy, Environment & Utilities'),
    ('Water and Sanitation', 'Energy, Environment & Utilities'),
    ('Environmental Monitoring', 'Energy, Environment & Utilities'),
    ('Electrical Maintenance', 'Energy, Environment & Utilities'),
    ('Excel', 'Finance & Accounting'),
    ('QuickBooks', 'Finance & Accounting'),
    ('Reconciliation', 'Finance & Accounting'),
    ('Invoicing', 'Finance & Accounting'),
    ('Accounting', 'Finance & Accounting'),
    ('Payroll', 'Finance & Accounting'),
    ('Financial Reporting', 'Finance & Accounting'),
    ('Tax Preparation', 'Finance & Accounting'),
    ('Patient Care', 'Healthcare & Social Care'),
    ('Community Health Outreach', 'Healthcare & Social Care'),
    ('First Aid', 'Healthcare & Social Care'),
    ('Medical Records Management', 'Healthcare & Social Care'),
    ('Caregiving', 'Healthcare & Social Care'),
    ('Health Education', 'Healthcare & Social Care'),
    ('Community Mobilization', 'Community & Development Services'),
    ('NGO Program Support', 'Community & Development Services'),
    ('Monitoring and Evaluation', 'Community & Development Services'),
    ('Social Work', 'Community & Development Services'),
    ('Grant Writing', 'Community & Development Services'),
    ('Security Guarding', 'Security & Safety'),
    ('Access Control', 'Security & Safety'),
    ('CCTV Monitoring', 'Security & Safety'),
    ('Fire Safety', 'Security & Safety'),
    ('Occupational Safety', 'Security & Safety'),
    ('Food Preparation', 'Hospitality & Tourism'),
    ('Catering', 'Hospitality & Tourism'),
    ('Hotel Operations', 'Hospitality & Tourism'),
    ('Housekeeping', 'Hospitality & Tourism'),
    ('Tour Guiding', 'Hospitality & Tourism'),
    ('Event Coordination', 'Hospitality & Tourism'),
    ('Guest Relations', 'Hospitality & Tourism'),
    ('Inventory Management', 'Logistics & Transport'),
    ('Warehouse Operations', 'Logistics & Transport'),
    ('Fleet Coordination', 'Logistics & Transport'),
    ('Delivery Planning', 'Logistics & Transport'),
    ('Supply Chain Coordination', 'Logistics & Transport'),
    ('Dispatch Operations', 'Logistics & Transport'),
    ('Machine Operation', 'Manufacturing & Engineering'),
    ('Quality Control', 'Manufacturing & Engineering'),
    ('Production Planning', 'Manufacturing & Engineering'),
    ('Mechanical Maintenance', 'Manufacturing & Engineering'),
    ('CAD Drafting', 'Manufacturing & Engineering'),
    ('Electronics Repair', 'Manufacturing & Engineering'),
    ('Digital Marketing', 'Marketing & Communications'),
    ('Social Media Management', 'Marketing & Communications'),
    ('Content Writing', 'Marketing & Communications'),
    ('Public Relations', 'Marketing & Communications'),
    ('Sales Prospecting', 'Marketing & Communications'),
    ('Market Research', 'Marketing & Communications'),
    ('Brand Strategy', 'Marketing & Communications'),
    ('French-English Translation', 'Media & Languages'),
    ('English-French Translation', 'Media & Languages'),
    ('Interpretation', 'Media & Languages'),
    ('Local Language Translation', 'Media & Languages'),
    ('Journalism', 'Media & Languages'),
    ('Community Radio Production', 'Media & Languages'),
    ('Point of Sale Operations', 'Retail & Customer Service'),
    ('Merchandising', 'Retail & Customer Service'),
    ('Retail Operations', 'Retail & Customer Service'),
    ('Stock Management', 'Retail & Customer Service'),
    ('Customer Support', 'Retail & Customer Service'),
    ('Sales', 'Retail & Customer Service'),
    ('HTML', 'Technology & Digital'),
    ('CSS', 'Technology & Digital'),
    ('JavaScript', 'Technology & Digital'),
    ('React', 'Technology & Digital'),
    ('Git', 'Technology & Digital'),
    ('Web Development', 'Technology & Digital'),
    ('IT Support', 'Technology & Digital'),
    ('Network Administration', 'Technology & Digital'),
    ('Data Analysis', 'Technology & Digital'),
    ('Database Management', 'Technology & Digital'),
    ('Cybersecurity Fundamentals', 'Technology & Digital'),
    ('Mobile App Development', 'Technology & Digital'),
    ('Digital Literacy', 'Technology & Digital'),
]


def register_commands(app):
    @app.cli.command('send-test-email')
    @click.argument('recipient')
    def send_test_email(recipient):
        """Send a one-off test message to a recipient address."""
        from app.services.email import send_email

        if send_email(
            recipient,
            'MekWOK email test',
            'This is a test message from MekWOK. Email delivery is working.',
        ):
            click.echo('Test email sent.')
            return
        raise click.ClickException(
            'Test email failed. Check EMAIL_PROVIDER, the provider credentials, '
            'MAIL_DEFAULT_SENDER, and the application logs.'
        )

    @app.cli.command('bootstrap-db')
    def bootstrap_db():
        """Create missing tables and safely add missing nullable model columns."""
        db.create_all()
        from sqlalchemy import inspect
        from sqlalchemy.schema import CreateColumn

        inspector = inspect(db.engine)
        existing_tables = set(inspector.get_table_names())
        added_columns = []
        unsafe_columns = []
        with db.engine.begin() as connection:
            preparer = connection.dialect.identifier_preparer
            for table in db.metadata.sorted_tables:
                if table.name not in existing_tables:
                    continue
                existing_columns = {
                    column['name']
                    for column in inspector.get_columns(table.name, schema=table.schema)
                }
                for column in table.columns:
                    if column.name in existing_columns:
                        continue
                    if not column.nullable and column.server_default is None:
                        unsafe_columns.append(f'{table.name}.{column.name}')
                        continue
                    table_name = preparer.format_table(table)
                    column_ddl = str(
                        CreateColumn(column).compile(dialect=connection.dialect)
                    )
                    connection.exec_driver_sql(
                        f'ALTER TABLE {table_name} ADD COLUMN {column_ddl}'
                    )
                    added_columns.append(f'{table.name}.{column.name}')
            if 'employer_profiles' in existing_tables:
                connection.exec_driver_sql(
                    "UPDATE employer_profiles SET verification_status = 'verified' "
                    "WHERE verified = TRUE AND verification_status = 'unverified'"
                )
        if unsafe_columns:
            raise click.ClickException(
                'Existing database is missing required columns that cannot be '
                'added safely without data migration: '
                f'{", ".join(unsafe_columns)}. Create and review a Flask-Migrate '
                'migration, then run `flask --app wsgi:app db upgrade`.'
            )
        if added_columns:
            click.echo(f'Added missing nullable columns: {", ".join(added_columns)}.')
        for old_category, new_category in LEGACY_CATEGORY_NAMES.items():
            db.session.query(Skill).filter_by(category=old_category).update(
                {Skill.category: new_category}, synchronize_session=False,
            )
            db.session.query(Job).filter_by(category=old_category).update(
                {Job.category: new_category}, synchronize_session=False,
            )
            db.session.query(Assessment).filter_by(category=old_category).update(
                {Assessment.category: new_category}, synchronize_session=False,
            )
        for skill_name, category in SKILL_CATEGORY_OVERRIDES.items():
            db.session.query(Skill).filter_by(name=skill_name).update(
                {Skill.category: category}, synchronize_session=False,
            )
        existing = {skill.name for skill in Skill.query.all()}
        for name, category in SKILLS:
            if name not in existing:
                db.session.add(Skill(name=name, category=category))
        db.session.commit()
        click.echo('Database schema created and starter skills loaded.')

    @app.cli.command('create-admin')
    @click.option('--email', prompt=True)
    @click.option('--password', prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin(email, password):
        """Create an administrator account."""
        email = email.strip().lower()
        if User.query.filter_by(email=email).first():
            raise click.ClickException('That email already exists.')
        user = User(email=email, role='admin')
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        from app.auth.verify_routes import send_verification_email
        if send_verification_email(user):
            click.echo('Administrator created; verification email sent.')
        else:
            click.echo(
                'Administrator created, but verification email could not be sent. '
                'Check email provider settings; the account can request a resend at /auth/verify.',
                err=True,
            )

    @app.cli.command('seed-demo')
    @click.option('--force', is_flag=True, help='Replace demo data if it exists.')
    def seed_demo(force):
        """Seed clearly labelled demo users and sample opportunities."""
        demo_emails = {
            'demo.talent@mekwok.local': 'talent',
            'demo.sme@mekwok.local': 'employer',
        }
        if force:
            for email in demo_emails:
                old = User.query.filter_by(email=email).first()
                if old:
                    db.session.delete(old)
            db.session.commit()

        existing_demo_users = {
            email: User.query.filter_by(email=email).first()
            for email in demo_emails
        }
        existing_users = {
            email: user for email, user in existing_demo_users.items() if user
        }
        if existing_users and len(existing_users) != len(demo_emails):
            raise click.ClickException(
                'Demo data is incomplete. Use `seed-demo --force` to recreate it.'
            )
        if existing_users:
            for email, user in existing_users.items():
                if user.role != demo_emails[email]:
                    raise click.ClickException(
                        f'The demo account {email} has an unexpected role. '
                        'Use `seed-demo --force` to recreate it.'
                    )
                user.is_email_verified = True
            db.session.commit()
            click.echo('Demo data already exists; demo accounts are verified.')
            return
        skills = {s.name: s for s in Skill.query.all()}
        talent_user = User(
            email='demo.talent@mekwok.local',
            role='talent',
            is_email_verified=True,
        )
        talent_user.set_password('DemoTalent@123')
        employer_user = User(
            email='demo.sme@mekwok.local',
            role='employer',
            is_email_verified=True,
        )
        employer_user.set_password('DemoEmployer@123')
        db.session.add_all([talent_user, employer_user])
        db.session.flush()
        talent = TalentProfile(
            user_id=talent_user.id, full_name='Demo Talent',
            headline='Junior Frontend Developer', city='Douala',
            bio='Demo profile for product testing.', trust_score=78,
            verification_status='verified',
        )
        talent.skills = [skills['HTML'], skills['CSS'], skills['JavaScript'], skills['Git']]
        employer = EmployerProfile(
            user_id=employer_user.id, business_name='Demo SME Cameroon',
            industry='Technology', city='Douala', verified=True,
            description='Demo employer profile for testing MekWOK.',
        )
        db.session.add_all([talent, employer])
        db.session.flush()
        job = Job(
            employer_id=employer.id,
            title='Junior Frontend Developer Apprentice',
            description='Build responsive interfaces, collaborate with a senior developer and ship a portfolio-ready client project.',
            category='Technology & Digital', engagement_type='Apprenticeship',
            work_type='Hybrid', city='Douala', duration_weeks=12,
            salary_min=75000, salary_max=100000, status='published',
        )
        job.skills = [skills['HTML'], skills['CSS'], skills['JavaScript'], skills['Git']]
        db.session.add(job)
        db.session.commit()
        click.echo('Demo users and opportunity created.')

    @app.cli.command('seed-assessments')
    def seed_assessments():
        """Create starter skill assessments for the initial categories."""
        if Assessment.query.first():
            click.echo('Assessments already exist.')
            return
        import json
        banks = [
            (
                'Frontend Foundations', 'Technology & Digital',
                [
                    ('What does CSS primarily control?', ['Database records', 'Page presentation', 'Server routing', 'Email delivery'], 1),
                    ('Which technology is primarily used to create page structure?', ['HTML', 'SQL', 'SMTP', 'Redis'], 0),
                    ('Which command creates a Git commit?', ['git push', 'git pull', 'git commit', 'git clone'], 2),
                ],
            ),
            (
                'Creative Design Foundations', 'Creative Arts & Design',
                [
                    ('Which format is generally best for an editable logo asset?', ['SVG', 'TXT', 'CSV', 'MP3'], 0),
                    ('What does typography primarily concern?', ['Type design and arrangement', 'Database security', 'Network routing', 'Payroll tax'], 0),
                    ('Which tool is commonly used for interface design?', ['Figma', 'PostgreSQL', 'Gunicorn', 'Redis'], 0),
                ],
            ),
            (
                'Bookkeeping Foundations', 'Finance & Accounting',
                [
                    ('What is reconciliation?', ['Comparing records to confirm they agree', 'Designing a logo', 'Deploying a server', 'Writing CSS'], 0),
                    ('An invoice is primarily used to:', ['Request payment for goods or services', 'Store passwords', 'Create a website', 'Resize an image'], 0),
                    ('Which tool is widely used for spreadsheet-based bookkeeping?', ['Excel', 'Figma', 'Git', 'HTML'], 0),
                ],
            ),
        ]
        for name, category, questions in banks:
            assessment = Assessment(name=name, category=category, duration_minutes=20, pass_score=70)
            db.session.add(assessment)
            db.session.flush()
            for prompt, choices, correct in questions:
                db.session.add(AssessmentQuestion(
                    assessment_id=assessment.id,
                    prompt=prompt,
                    choices=json.dumps(choices),
                    correct_index=correct,
                ))
        db.session.commit()
        click.echo('Starter assessments created.')
