# api.py - Exposes tenant-scoped branch, warehouse, and membership REST endpoints.
from rest_framework import serializers

from apps.tenancy.models import Branch, Invitation, Membership, Warehouse
from common.api.tenant_views import (
    TenantDetailView,
    TenantListCreateView,
    TenantReadOnlyListView,
)


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = ("id", "code", "name", "address", "state_code", "is_active", "version", "created_at", "updated_at")
        read_only_fields = ("id", "version", "created_at", "updated_at")


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = (
            "id",
            "branch",
            "code",
            "name",
            "warehouse_type",
            "address",
            "is_active",
            "version",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "version", "created_at", "updated_at")


class MembershipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Membership
        fields = ("id", "user", "staff_username", "status", "joined_at", "created_at", "updated_at")
        read_only_fields = ("id", "user", "status", "joined_at", "created_at", "updated_at")


class BranchListCreateView(TenantListCreateView):
    model = Branch
    serializer_class = BranchSerializer
    read_permission = "tenancy.branch.read"
    write_permission = "tenancy.branch.manage"
    ordering = ("code", "id")
    scope_branch_field = "id"


class BranchDetailView(TenantDetailView):
    model = Branch
    serializer_class = BranchSerializer
    read_permission = "tenancy.branch.read"
    write_permission = "tenancy.branch.manage"
    scope_branch_field = "id"


class WarehouseListCreateView(TenantListCreateView):
    model = Warehouse
    serializer_class = WarehouseSerializer
    read_permission = "tenancy.warehouse.read"
    write_permission = "tenancy.warehouse.manage"
    ordering = ("code", "id")
    scope_branch_field = "branch"
    scope_warehouse_field = "id"


class WarehouseDetailView(TenantDetailView):
    model = Warehouse
    serializer_class = WarehouseSerializer
    read_permission = "tenancy.warehouse.read"
    write_permission = "tenancy.warehouse.manage"
    scope_branch_field = "branch"
    scope_warehouse_field = "id"


class MembershipListView(TenantReadOnlyListView):
    model = Membership
    serializer_class = MembershipSerializer
    read_permission = "tenancy.membership.read"
    ordering = ("created_at", "id")


class InvitationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invitation
        fields = ("id", "email", "staff_username", "invited_by", "expires_at", "consumed_at", "status", "created_at")
        read_only_fields = fields


class InvitationListView(TenantReadOnlyListView):
    model = Invitation
    serializer_class = InvitationSerializer
    read_permission = "tenancy.invitation.read"
