"""Редактирование текста уведомления об успешном автоплатеже.

Сообщение («Автоплатёж выполнен…») собирается в monitoring_service. По
умолчанию берётся перевод из лока́лей, а этот роут даёт админу положить
переопределение в ``system_settings`` — как сравнение тарифов, без
миграции. Пустая строка возвращает стандартный перевод.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.crud.system_setting import get_setting_value, upsert_system_setting
from app.database.models import User

from ..dependencies import get_cabinet_db, require_permission


router = APIRouter(tags=['Notifications'])

TEMPLATE_KEY = 'autopay_success_template'
MAX_TEMPLATE_LENGTH = 4000

PLACEHOLDERS = ['{days}', '{amount}', '{balance}', '{tariff}', '{topup_link}', '{topup_url}']


class AutopayTemplateResponse(BaseModel):
    template: str = Field(default='', description='Пусто — используется стандартный перевод')


class AutopayTemplateUpdateRequest(BaseModel):
    template: str = Field(default='', max_length=MAX_TEMPLATE_LENGTH)


async def load_autopay_template_override(db: AsyncSession) -> str:
    """Переопределение шаблона; пустая строка — стандартный перевод."""
    value = await get_setting_value(db, TEMPLATE_KEY)
    return (value or '').strip()


@router.get('/admin/notifications/autopay-template', response_model=AutopayTemplateResponse)
async def get_autopay_template(
    admin: User = Depends(require_permission('settings:read')),
    db: AsyncSession = Depends(get_cabinet_db),
) -> AutopayTemplateResponse:
    del admin
    return AutopayTemplateResponse(template=await load_autopay_template_override(db))


@router.put('/admin/notifications/autopay-template', response_model=AutopayTemplateResponse)
async def update_autopay_template(
    payload: AutopayTemplateUpdateRequest,
    admin: User = Depends(require_permission('settings:edit')),
    db: AsyncSession = Depends(get_cabinet_db),
) -> AutopayTemplateResponse:
    del admin
    template = payload.template.strip()
    # Пустой шаблон = вернуться к стандартному переводу, валидация не нужна.
    if template and ('{days}' not in template or '{amount}' not in template):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Template must contain at least {days} and {amount} placeholders',
        )
    await upsert_system_setting(db, TEMPLATE_KEY, template)
    return AutopayTemplateResponse(template=template)
