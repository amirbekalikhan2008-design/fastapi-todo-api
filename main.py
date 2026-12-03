from fastapi import FastAPI
from database import Base, engine
from schemas import TodoUpdate
import models
from models import Todo
from schemas import TodoCreate, TodoResponse
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import select
from database import get_db
from models import User
from schemas import UserCreate, UserResponse, Token
from security import (
    hash_password,
    verify_password,
    create_access_token)
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from security import decode_access_token
Base.metadata.create_all(bind=engine)
app = FastAPI(
    title="Todo REST API",
    description="FastAPI негізіндегі тапсырмаларды басқару жүйесі",
    version="1.0.0")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)):
    error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Авторизация қажет немесе токен жарамсыз",
        headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = decode_access_token(token)
        username = payload.get("sub")
        if not isinstance(username, str) or not username:
            raise error
    except InvalidTokenError:
        raise error
    user = db.scalar(
        select(User).where(User.username == username))
    if user is None:
        raise error
    return user
@app.get("/")
def home():
    return {
        "message": "Todo API жұмыс істеп тұр!",
        "status": "ok"}
@app.get("/health")
def health():
    return {"status": "healthy"}
@app.post("/register", response_model=UserResponse, status_code=201)
def register(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.scalar(
        select(User).where(User.username == user.username))
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Бұл пайдаланушы тіркелген"
        )
    new_user = User(
        username=user.username,
        hashed_password=hash_password(user.password))
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user
@app.post("/token", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)):
    user = db.scalar(
        select(User).where(
            User.username == form_data.username))
    if not user or not verify_password(
        form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Логин немесе құпиясөз қате",
            headers={"WWW-Authenticate": "Bearer"})
    token = create_access_token(user.username)
    return {
        "access_token": token,
        "token_type": "bearer"}
@app.get("/me", response_model=UserResponse)
def read_me(current_user: User = Depends(get_current_user)):
    return current_user
@app.post("/todos", response_model=TodoResponse, status_code=201)
def create_todo(
    todo: TodoCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)):
    new_todo = Todo(
        title=todo.title,
        description=todo.description,
        completed=False,
        owner_id=current_user.id)
    db.add(new_todo)
    db.commit()
    db.refresh(new_todo)
    return new_todo
@app.get("/todos", response_model=list[TodoResponse])
def get_todos(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)):
    todos = db.scalars(
        select(Todo).where(Todo.owner_id == current_user.id)
    ).all()
    return todos

@app.patch("/todos/{todo_id}", response_model=TodoResponse)
def update_todo(
    todo_id: int,
    changes: TodoUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)):
    todo = db.scalar(
        select(Todo).where(
            Todo.id == todo_id,
            Todo.owner_id == current_user.id))
    if todo is None:
        raise HTTPException(
            status_code=404,
            detail="Тапсырма табылмады")
    for field, value in changes.model_dump(
        exclude_unset=True
    ).items():
        setattr(todo, field, value)
    db.commit()
    db.refresh(todo)
    return todo
@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(
    todo_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)):
    todo = db.scalar(
        select(Todo).where(
            Todo.id == todo_id,
            Todo.owner_id == current_user.id))
    if todo is None:
        raise HTTPException(
            status_code=404,
            detail="Тапсырма табылмады")
    db.delete(todo)
    db.commit()