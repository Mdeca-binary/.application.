import os
import uuid
import asyncio
import shutil

from datetime import (timedelta, 
                      datetime, 
                      timezone, 
                      UTC)
from typing import Annotated

import jwt
from jwt.exceptions import InvalidTokenError

from sqlalchemy import (select, 
                        or_, 
                        delete,
                        func, 
                        )
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload, undefer, load_only

from fastapi import (Depends, 
                     status, 
                     BackgroundTasks, 
                     Security, 
                     File, 
                     UploadFile, 
                     Query)
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import HTTPException
from fastapi.security import (SecurityScopes,
                              OAuth2PasswordRequestForm)


from configurations.settings import (EncryptionConfiguration, 
                                     oauth2_scheme, 
                                     UploadConfiguration)
from rdms.schema import (UserInDB, 
                         TargetResponse,
                         ImageOut, 
                         ProfileOut,  
                         PaginationResponse, 
                         PaginationParams, 
                         ContentResponse, 
                         TokenData, 
                         Token, 
                         AvatarSchema, 
                         Post, 
                         RateSystem, 
                         ImagePostingSchema)
from rdms.utils import get_session
from rdms.models import (UserModel, 
                         RevokedToken, 
                         ImagePostingModel, 
                         AvatarModel)



encryption_config = EncryptionConfiguration()
encryption_config = encryption_config.pwd_context

upload_config = UploadConfiguration()

class PasswordValidation:
    
    def encrypt_secret_key(self, plain_text: str | None):
        return encryption_config.hash(secret=plain_text)
    
    def verify_password(self, text_field: str | None, secret_key:str):
            return encryption_config.verify(secret=text_field, hash=secret_key)

class CryptoJWT:
    
    SECRET_KEY = "19199192029-20w9236789304o3oi4kemde0-3ekd,.spcjuydjnckmx[0-p[3lp4r,.d;'c-]]cd89uijklp4[red]"
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 30
    
    async def get_user(self, username: str, session: AsyncSession = Depends(get_session)):
        # searching for a username in the db
        query = select(UserModel).where(UserModel.username == username)
        find_user = await session.execute(query)
        return find_user.scalar_one_or_none()
    
    def create_access_token(self, user_data: dict,  expire_delta: timedelta | None = None):
        to_encode = user_data.copy()
        if expire_delta:
            expire = datetime.now(timezone.utc) + expire_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=15)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, self.SECRET_KEY, algorithm=self.ALGORITHM)
        return encoded_jwt
    
    async def get_current_user(self, security_scopes: SecurityScopes, 
                               token: Annotated[str, Depends(oauth2_scheme)], 
                               session: AsyncSession = Depends(get_session)):
        if security_scopes.scopes:
            authenticate_value = f'Bearer scope="{security_scopes.scope_str}"'
        else:
            authenticate_value = "Bearer"
        def unauthorized(reason: str):
            return HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, 
                detail=reason, 
                headers={"WWW-Authenticate": authenticate_value}
            )
        try:
            payload = jwt.decode(token, self.SECRET_KEY, algorithms=[self.ALGORITHM])
        except jwt.ExpiredSignatureError:
            raise unauthorized("Token expired")
        except jwt.InvalidAlgorithmError as e:
            raise unauthorized(f"Token Invalid: {e}")
        print("TOKEN PAYLOAD: ", payload)
        username = payload.get("sub")
        if not username:
            raise unauthorized("Token has not 'sub'")
        token_scopes = payload.get("scope", [])
        if isinstance(token_scopes, str):
            token_scopes = token_scopes.split()
        
        for needed in security_scopes.scopes:
            if needed not in token_scopes:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN, 
                    detail={"message": f"Missing scope: {needed}"}, 
                    headers={"WWW-Authenticate": authenticate_value}, 
                )
        user = await self.get_user(username, session)
        if user is None:
            raise unauthorized(f"User '{username}' not found.")
        return user
       
                            
class UserRepository(PasswordValidation):
    _jwt = CryptoJWT()
    
    async def repository(self, 
                         current_user: Annotated[UserInDB, Security(_jwt.get_current_user, scopes=["items:read"])], 
                         page:int = Query(1, ge=1),
                         page_size:int = Query(20, ge=1, le=100), 
                         session: AsyncSession = Depends(get_session)) -> JSONResponse:
        offset = (page - 1) * page_size
        # counting query
        count_query = select(func.count()).select_from(ImagePostingModel)
        total_result = await session.execute(count_query)
        total = total_result.scalar()
        
        
        data_query = (
            select(ImagePostingModel)
            .order_by(ImagePostingModel.id.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await session.execute(data_query)
        items = result.scalars().all()
        
        asyncio.sleep(2)
        
        return JSONResponse(
            status_code=status.HTTP_200_OK, 
            content=jsonable_encoder(
                {
                    "item": items, 
                    "page": page, 
                    "page_size": page_size, 
                    "total": total
                }
                ),
            headers={
                "X-Pagination-Status": "ok", 
                "Cache-Control": "no-store", 
                "Pragma": "no-cache"
            }
        )
        
    async def search_repository(self, search: Annotated[TargetResponse, str], 
                                session: AsyncSession = Depends(get_session)) -> JSONResponse:
        query_fields = (
            select(UserModel)
            .options(selectinload(UserModel.images))
            .where(UserModel.username == search.target)
        )
        result = session.execute(query_fields)
        result_found = (await result).scalar_one_or_none()
        search_data = ProfileOut.model_validate(result_found)
        # pointer
        target = None
        if result_found is None:
            target = "Search not found."
            return JSONResponse(
                status_code=status.HTTP_200_OK, 
                content={
                    "target": target
                }, 
                headers={
                    "X-Search-Data": "not found", 
                    "Cache-control": "no-store", 
                    "Pragma": "no-cache"
                }
            )
            
        target = search_data
        
        await asyncio.sleep(2)
        
        return JSONResponse(
            status_code=status.HTTP_200_OK, 
            content={"target": target.model_dump(mode="json")},  
            headers={
                "X-Search-Data": "found", 
                "Cache-Control": "no-store",
                "Pragma": "no-cache"
            }
        )
    
    async def registering_user_to_db(self, user:Annotated[UserInDB, str], 
                                    session:AsyncSession = Depends(get_session)) -> JSONResponse:
        query_fields = select(UserModel).where(or_(UserModel.username == user.username, 
                                                  UserModel.email == user.email))
        result = session.execute(query_fields)
        result_exist = (await result).scalar_one_or_none()
        if (not user.username or user.email) and (result_exist is None): # checks if you are registering using an email or username
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Your email and username are empty, fill one of them"       
            )
        elif not user.hash_pwd:
            raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Your password field is empty, can you fill it."       
                )
        else:
            _user = UserModel(
                username=user.username, 
                email=user.email, 
                hashed_pwd=self.encrypt_secret_key(user.hash_pwd),
            )
        session.add(_user)
        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email or username already exist, please check your username or email field again."
            )
        await session.refresh(_user)
        access_token = self._jwt.create_access_token(
            user_data={
                "sub": user.username,
                "scope": ["user:me", "items:read"],
            },
            expire_delta=timedelta(minutes=self._jwt.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        await asyncio.sleep(delay=5)
        
        return JSONResponse(
            content=jsonable_encoder(
                {
                    "message": "Account successfully created.",
                    "user": {
                        "user_id": _user.user_id, 
                        "username": _user.username,
                        "email": _user.email,
                    }, 
                    "access_token": access_token,
                    "token_type": "bearer"
                },
            ),
            headers={
                "X-Account-Status": "created", 
                "Location": "/home", 
                "Cache-Control": "no-store",
                "Pragma": "no-cache"
            },
            status_code=status.HTTP_201_CREATED,
        )
            
    async def authenticate_user(self, form: Annotated[OAuth2PasswordRequestForm, Depends()], session: AsyncSession = Depends(get_session)) -> JSONResponse:
        query = select(UserModel).where(or_(UserModel.username == \
                        form.username, UserModel.email == form.email))
        results = session.execute(query)
        exists = (await results).scalar_one_or_none()
        if form.username or form.email and exists is not None:
            if self.verify_password(form.hash_pwd, exists.hashed_pwd) == True:
                access_token = self._jwt.create_access_token(
                    user_data={
                        "sub": form.username, 
                        "scope": ["user:me", "items:read", "items:write"], 
                    }, 
                    expire_delta=timedelta(minutes=self._jwt.ACCESS_TOKEN_EXPIRE_MINUTES)
                )
            else:
                raise HTTPException(
                    detail="Incorrect password.",
                    headers={"WWW-Authenticate": "Bearer"},
                    status_code=status.HTTP_401_UNAUTHORIZED, 
                )
        else:
            raise HTTPException(
                detail="Incorrect credentials.", 
                headers={"WWW-Authenticate": "Bearer"}, 
                status_code=status.HTTP_401_UNAUTHORIZED,                      
            )
            
        await asyncio.sleep(5)
        
        return JSONResponse(
            content={
                "message": "Logged successfully.", 
                "access_token": access_token, 
                "token_type": "bearer"
            },
            headers={
                "X-Account-Status": "logged",
                "Location": "/home",
                "Cache-Control": "no-store", 
                "Pragma": "no-cache",
            }
        )
        
    async def avatar(sef, current_user: Annotated[UserInDB, Security(_jwt.get_current_user, scopes=["user:me"])], 
                     file: UploadFile = File(...), 
                     session: AsyncSession = Depends(get_session)):
        path = upload_config.UPLOAD_DIR
        
        if file.content_type not in {"image/jpg", "image/jpeg", "image/png"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="extension: %s not allowed." %file.content_type
            )
        extension = os.path.splitext(file.filename)[1]
        # changing the filename into when it was posted
        rename_file = f"{datetime.now().strftime("%Y-%m-%d_%H-%M-%S")}{extension}"
        your_path = os.path.join(path, "%s"%current_user.username)
        avatar_path = os.path.join(your_path, "avatar")
        # create a folder using the username
        os.makedirs(avatar_path, exist_ok=True)
        image_path = os.path.join(avatar_path, rename_file)
        
        avatar = AvatarModel(
            user_id=current_user.user_id,
            image_url=image_path, 
            filename=rename_file, 
            content_type=file.content_type
            )
        
        session.add(avatar)
        
        try:
            await session.commit()
        except IntegrityError as e:
            await session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, 
                detail="%s" %e
            )
            
        await session.refresh(avatar)
        
        with open(image_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)        
        return JSONResponse(
            status_code=status.HTTP_201_CREATED, 
            content={
                "message": "Avatar, created successfully.", 
                "avatar": {
                    "id": avatar.id,
                    "filename": avatar.filename,
                    "image_url": avatar.image_url, 
                    "content_type": file.content_type                    
                }
            }, 
            headers={    
                     "X-Avatar-Status": "created", 
                     "Cache-control": "no-store", 
                     "Pragma": "no-cache"
            }
        )
        
    
    async def profile(self, current_user: Annotated[UserInDB, Security(_jwt.get_current_user, scopes=["user:me"])], 
                      session: AsyncSession = Depends(get_session)) -> JSONResponse:
        query = (
            select(UserModel)
            .options(
            load_only(UserModel.username, 
                      UserModel.email, 
                      raiseload=True),
            selectinload(UserModel.images),
            selectinload(UserModel.avatar)
            )
            .where(UserModel.username == current_user.username)
        )
        results = session.execute(query)
        results_found = (await results).scalar_one_or_none()
        profile_data = ProfileOut.model_validate(results_found)
        
        return JSONResponse(
            status_code=status.HTTP_200_OK, 
            content={"me": profile_data.model_dump(mode="json")},
            headers={
                "X-Profile-status": "OK", 
                "Cache-Control": "no-store", 
                "Pragma": "no-cache"
            }
        )
    
    async def change_credentials(self, scheme: Annotated[UserInDB, str], 
                            user: UserModel = Security(_jwt.get_current_user, scopes=["user:me"]), 
                           session: AsyncSession = Depends(get_session)) -> JSONResponse:
        if scheme.username.rstrip("") == "":
            scheme.username = user.username
        
        elif scheme.username == user.username:
            pass
        
        if scheme.email.rstrip("") == "":
            scheme.email = user.email
        
        elif scheme.email == user.email:
            pass
        
        else:
            user.email = scheme.email
        
        try:
            await session.commit()
            await session.refresh(user)
        except IntegrityError:
            await session.rollback()
            
        await asyncio.sleep(5)
        
        return JSONResponse(
            content=jsonable_encoder(
                {
                    "message": "credentials have been changed successfully."
                }
            ),
            headers={
                "X-Account-Status": "credentials updated", 
                "Cache-control": "no-store", 
                "Pragma": "no-cache"
                }, 
            status_code=status.HTTP_200_OK
        )
    
    async def image_posts(self, 
                          current_user: Annotated[UserInDB, Security(_jwt.get_current_user, scopes=["items:write"])],
                          file: UploadFile = File(...), 
                          session: AsyncSession = Depends(get_session)) -> JSONResponse:
        path = upload_config.UPLOAD_DIR # path for uploads e.g (images)
        
        # check if the content doesn't cross the given boundaries
        if file.content_type not in {"image/jpg", "image/jpeg", "image/png"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="extension %s not allowed" %file.content_type
            )
        extension = os.path.splitext(file.filename)[1]
        # changing the filename into when it was posted
        rename_file = f"{datetime.now().strftime("%Y-%m-%d_%H-%M-%S")}{extension}"
        your_path = os.path.join(path, "%s"%current_user.username)
        # create a folder using the username
        os.makedirs(your_path, exist_ok=True)
        image_path = os.path.join(your_path, rename_file)
        
        post = ImagePostingModel(
            user_id=current_user.user_id,
            image_url=image_path, 
            filename=rename_file, 
            content_type=file.content_type
            )
        session.add(post)
        
        try:
            await session.commit()
        except IntegrityError as e:
            await session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, 
                detail="%s" %e
            )
            
        await session.refresh(post)
        
        with open(image_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        return JSONResponse(
            status_code=status.HTTP_201_CREATED, 
            content={
                "post": {
                    "id": post.id,
                    "filename": post.filename,
                    "image_url": post.image_url, 
                    "content_type": file.content_type
                }    
            }, 
            headers={
                "X-Post-Status": "post created successful", 
                "Cache-control": "no-store", 
                "Pragma": "no-cache"
            }
        )

    async def logout_user(self, token: str, session: AsyncSession) -> JSONResponse:
        try:
            payload = jwt.decode(
                token, self._jwt.SECRET_KEY, algorithms=[self._jwt.ALGORITHM]
            )
        except jwt.InvalidTokenError:
            payload = None
        if payload and payload.get("jti"):
            now = datetime.now(timezone.utc)
            await session.execute(delete(RevokedToken).where(RevokedToken.expires_at < now))
            session.add(RevokedToken(
                jti=payload["jti"], 
                expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
            ))
            try:
                await session.commit()
            except IntegrityError:
                await session.rollback()
                
        asyncio.sleep(5)
        
        return JSONResponse(
            status_code=status.HTTP_200_OK, 
            content={"message": "Logged out successfully."}, 
            headers={
                "X-Account-Status": "logged-out.", 
                "Cache-Control": "no-store", 
                "Pragma": "no-cache", 
            }
        )
     