from app.database import SessionLocal, Base, engine
from app.models import User

Base.metadata.create_all(bind=engine)
db = SessionLocal()
u = db.query(User).filter(User.id == 1).first()
print('user-before', u)
if not u:
    db.add(User(id=1, email='default1@example.com', hashed_password='x', full_name='Default User'))
    db.commit()
    print('created-user')
db.close()
