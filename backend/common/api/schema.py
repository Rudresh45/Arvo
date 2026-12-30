# schema.py - Customizes drf-spectacular OpenAPI schemas for paginated tenant lists and operation IDs.
from functools import lru_cache
from typing import Any

from drf_spectacular.openapi import AutoSchema
from rest_framework import serializers

from common.api.tenant_views import TenantListCreateView, TenantReadOnlyListView


@lru_cache(maxsize=128)
def paginated_response_serializer(
    item_serializer_cls: type[serializers.Serializer],
) -> type[serializers.Serializer]:
    name = f"Paginated{item_serializer_cls.__name__}"
    attrs = {
        "results": item_serializer_cls(many=True),
        "limit": serializers.IntegerField(),
        "offset": serializers.IntegerField(),
        "has_more": serializers.BooleanField(),
    }
    return type(name, (serializers.Serializer,), attrs)


class ArvoAutoSchema(AutoSchema):
    def get_operation_id(self) -> str:
        op_id = super().get_operation_id()
        if (
            isinstance(self.view, TenantReadOnlyListView)
            and self.method == "GET"
            and op_id.endswith("_retrieve")
        ):
            return f"{op_id[:-9]}_list"
        return op_id

    def get_response_serializers(self) -> Any:
        if isinstance(self.view, TenantReadOnlyListView) and self.method == "GET":
            ser_cls = getattr(self.view, "serializer_class", None)
            if ser_cls is not None:
                return {"200": paginated_response_serializer(ser_cls)}
        if isinstance(self.view, TenantListCreateView) and self.method == "POST":
            ser_cls = getattr(self.view, "serializer_class", None)
            if ser_cls is not None:
                return {"201": ser_cls}
        return super().get_response_serializers()
