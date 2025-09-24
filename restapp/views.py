from django.shortcuts import render, redirect
from django.contrib import messages
from .models import HeadItem, HeadWaiter, KOT, SaleMaster, SaleDetails
from .forms import ItemForm, WaiterForm, KOTForm, SaleMasterForm, SaleDetailsForm
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.utils.timezone import now
from django.db.models import Sum
import json
from datetime import date
from datetime import datetime
from collections import defaultdict
from collections import defaultdict
from django.shortcuts import render
from .models import SaleMaster, HeadWaiter
from django.db.models import Q
from datetime import datetime
from django.utils.dateparse import parse_date

@login_required(login_url='login')
def home(request):
    # Aapka existing home logic
    return render(request, 'restapp/home.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('home')  # Login ke baad home page
        else:
            messages.error(request, "Invalid username or password")
    return render(request, 'restapp/login.html')
    

def logout_view(request):
    logout(request)
    return redirect('login')



# ---------- Item View ----------
def item_view(request):
    form = ItemForm()
    items = HeadItem.objects.all()

    if request.method == "POST":
        form = ItemForm(request.POST)

        if request.POST.get("action") == "save":
            if form.is_valid():
                form.save()
                messages.success(request, "Item saved successfully!")
                return redirect("item")

        elif request.POST.get("action") == "delete":
            name = request.POST.get("item")
            try:
                obj = HeadItem.objects.get(item=name)
                obj.delete()
                messages.success(request, "Item deleted successfully!")
            except HeadItem.DoesNotExist:
                messages.error(request, "Item not found!")

            return redirect("item")

    return render(request, "restapp/item.html", {
        "form": form,
        "items": items,
    })


# ---------- Waiter View ----------
def waiter_view(request):
    form = WaiterForm()
    waiters = HeadWaiter.objects.all()

    if request.method == 'POST':
        form = WaiterForm(request.POST)

        if request.POST.get('action') == 'save':
            if form.is_valid():
                form.save()
                messages.success(request, "Waiter saved successfully!")
                return redirect('waiter')

        elif request.POST.get('action') == 'delete':
            name = request.POST.get('waiter')
            try:
                obj = HeadWaiter.objects.get(waiter=name)
                obj.delete()
                messages.success(request, "Waiter deleted successfully!")
                return redirect('waiter')
            except HeadWaiter.DoesNotExist:
                messages.error(request, "Waiter not found!")

    return render(request, 'restapp/waiter.html', {
        'form': form,
        'waiters': waiters
    })

def kot_create(request):
    table_filter = request.POST.get('table_no') or request.GET.get('table_no', '')
    
    if request.method == 'POST':
        form = KOTForm(request.POST)
        if form.is_valid():
            kot = form.save(commit=False)
            kot.billmade = False
            kot.save()
            messages.success(request, f"KOT Entry #{kot.entry_no} saved successfully!")
            # Clear Item & Qty but keep TableNo
            form = KOTForm(initial={'table_no': kot.table_no})
    else:
        form = KOTForm(initial={'table_no': table_filter})
    
    # Filter grid by TableNo
    kot_entries = KOT.objects.filter(billmade=False)
    if table_filter:
        kot_entries = kot_entries.filter(table_no=table_filter)
    
    context = {
        'form': form,
        'kot_entries': kot_entries,
    }
    return render(request, 'restapp/kot_create.html', context)

def kot_list(request):
    # Only show KOTs where billmade=False
    kots = KOT.objects.filter(billmade=False)
    return render(request, 'restapp/kot_list.html', {'kots': kots})

# ✅ KOT Update
def kot_update(request, pk):
    kot = get_object_or_404(KOT, pk=pk)
    if request.method == "POST":
        form = KOTForm(request.POST, instance=kot)
        if form.is_valid():
            form.save()
            messages.success(request, "KOT updated successfully!")
            return redirect("kot_list")
    else:
        form = KOTForm(instance=kot)
    return render(request, "restapp/kot_create.html", {"form": form, "kot": kot})

# ✅ KOT Delete
def kot_delete(request, pk):
    kot = get_object_or_404(KOT, pk=pk)
    if request.method == "POST":  # sirf POST request pe delete karega
        kot.delete()
        messages.success(request, "KOT deleted successfully!")
        return redirect("kot_list")
    # Agar GET se call hua to direct list pe bhej do (template ki zarurat nahi)
    return redirect("kot_list")

def get_next_billno():
    last = SaleMaster.objects.order_by('-billno').first()
    return (last.billno + 1) if last else 1


def sale_form(request, billno=None):
    waiters = HeadWaiter.objects.all()
    items = HeadItem.objects.all()

    if billno:  # Update case
        sale = get_object_or_404(SaleMaster, billno=billno)
        # ✅ Using ModelForm instance for update
        form = SaleMasterForm(instance=sale)

        # ✅ Fetch existing sale items to populate items table
        details = SaleDetails.objects.filter(billno=sale)
        sale_items_json = json.dumps([
            {
                "name": d.item,
                "qty": d.qty,
                "rate": float(d.rate),
                "amt": float(d.itemamt)
            }
            for d in details
        ])
    else:  # New sale
        sale = None
        # ✅ Using ModelForm with initial billdate as today so new sale shows today's date
        form = SaleMasterForm(initial={'billdate': date.today()})
        sale_items_json = "[]"

    context = {
        "sale": sale,
        "form": form,  # ✅ Pass form to template for proper rendering
        "sale_items_json": sale_items_json,  # ✅ For JS items table
        "next_billno": get_next_billno(),
        "waiters": waiters,
        "items": items,
    }

    # ✅ Render sale_form.html which now uses {{ form.billdate }} to show today's date
    return render(request, "restapp/sale_form.html", context)

def get_table_items(request):
    table_no = request.GET.get("table_no")
    if not table_no:
        return JsonResponse({"error": "Table number is required"}, status=400)

    # Get pending KOT for that table
    kot_items = KOT.objects.filter(table_no=table_no, billmade=False)

    # Aggregate qty by item
    aggregated = kot_items.values("item__item").annotate(total_qty=Sum("qty"))
    result = []
    for ag in aggregated:
        item_obj = HeadItem.objects.get(item=ag["item__item"])
        result.append({
            "name": item_obj.item,
            "qty": ag["total_qty"],
            "rate": float(item_obj.rate),
            "amt": float(item_obj.rate) * ag["total_qty"],
        })

    return JsonResponse({"items": result})


def save_sale(request):
    if request.method == "POST":
        billno = int(request.POST.get("billno"))

        # ---- Get all values from form once ----
        tableno_raw = request.POST.get("tableno")
        party_val = request.POST.get("party")
        waiter_val = request.POST.get("waiter")
        billdate_val = request.POST.get("billdate")

        # ✅ Create a form instance (user-entered data preserve karne ke liye)
        form = SaleMasterForm(request.POST)

        # ✅ Table No must be required
        if not tableno_raw:
            messages.error(request, "Table Number is required.")
            return render(request, "restapp/sale_form.html", {
                "form": form,
                "sale": None,
                "sale_items_json": request.POST.get("items_json", "[]"),
                "next_billno": billno,
                "waiters": HeadWaiter.objects.all(),
                "items": HeadItem.objects.all(),
            })

        tableno = int(tableno_raw)

        # ✅ Party required
        if not party_val or party_val.strip() == "":
            messages.error(request, "Party name is required.")
            return render(request, "restapp/sale_form.html", {
                "form": form,
                "sale": None,
                "sale_items_json": request.POST.get("items_json", "[]"),
                "next_billno": billno,
                "waiters": HeadWaiter.objects.all(),
                "items": HeadItem.objects.all(),
            })

        # ✅ Waiter required
        if not waiter_val:
            messages.error(request, "Waiter is required.")
            return render(request, "restapp/sale_form.html", {
                "form": form,
                "sale": None,
                "sale_items_json": request.POST.get("items_json", "[]"),
                "next_billno": billno,
                "waiters": HeadWaiter.objects.all(),
                "items": HeadItem.objects.all(),
            })

        # ✅ Convert waiter into instance
        try:
            waiter_obj = HeadWaiter.objects.get(pk=waiter_val)
        except HeadWaiter.DoesNotExist:
            messages.error(request, "Invalid Waiter selected.")
            return render(request, "restapp/sale_form.html", {
                "form": form,
                "sale": None,
                "sale_items_json": request.POST.get("items_json", "[]"),
                "next_billno": billno,
                "waiters": HeadWaiter.objects.all(),
                "items": HeadItem.objects.all(),
            })

        # ✅ Save or update SaleMaster
        sale, created = SaleMaster.objects.update_or_create(
            billno=billno,
            defaults={
                "billdate": billdate_val,
                "party": party_val.strip(),
                "tableno": tableno,
                "waiter": waiter_obj,
                "billamt": request.POST.get("billamt") or 0,
                "discountper": request.POST.get("discountper") or 0,
                "discountamt": request.POST.get("discountamt") or 0,
                "adjustment": request.POST.get("adjustment") or 0,
                "netamt": request.POST.get("netamt") or 0,
                "remark": request.POST.get("remark"),
            },
        )

        # ✅ Save SaleDetails
        SaleDetails.objects.filter(billno=sale).delete()
        items_json = request.POST.get("items_json", "[]")
        items = json.loads(items_json)
        for it in items:
            SaleDetails.objects.create(
                billno=sale,
                item=it["name"],
                qty=it["qty"],
                rate=it["rate"],
                itemamt=it["amt"],
            )

        # ✅ Mark KOT as billmade=True for this table
        KOT.objects.filter(table_no=tableno, billmade=False).update(billmade=True)

        # ✅ Success message
        if created:
            messages.success(request, f"Sale Bill {billno} created successfully!")
        else:
            messages.success(request, f"Sale Bill {billno} updated successfully!")

        return redirect("sale_bill", billno=sale.billno)

    return redirect("sale_form")



def sale_report(request):
    # Get parameters
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    waiter_id = request.GET.get("waiter")
    report_type = request.GET.get("report_type", "date")

    # Default to today if not provided
    if not start_date:
        start_date = date.today().strftime("%Y-%m-%d")
    if not end_date:
        end_date = date.today().strftime("%Y-%m-%d")

    # Base queryset
    sales = SaleMaster.objects.all()
    if start_date:
        sales = sales.filter(billdate__gte=parse_date(start_date))
    if end_date:
        sales = sales.filter(billdate__lte=parse_date(end_date))

    if waiter_id and waiter_id != "all":
        sales = sales.filter(waiter_id=waiter_id)

    sales = sales.order_by("billdate")

    report_data = []

    if report_type == "date":
        # Group by Date
        grouped = (
            sales.values("billdate")
            .annotate(
                total_billamt=Sum("billamt"),
                total_discountamt=Sum("discountamt"),
                total_adjustment=Sum("adjustment"),
                total_netamt=Sum("netamt"),
            )
            .order_by("billdate")
        )
        for g in grouped:
            group_sales = sales.filter(billdate=g["billdate"])
            report_data.append({
                "group": g["billdate"],
                "items": group_sales,
                "totals": {
                    "total_billamt": g["total_billamt"],
                    "total_discountamt": g["total_discountamt"],
                    "total_adjustment": g["total_adjustment"],
                    "total_netamt": g["total_netamt"],
                }
            })

    elif report_type == "waiter":
        # Group by Date + Waiter
        grouped = (
            sales.values("billdate", "waiter__waiter")
            .annotate(
                total_billamt=Sum("billamt"),
                total_discountamt=Sum("discountamt"),
                total_adjustment=Sum("adjustment"),
                total_netamt=Sum("netamt"),
            )
            .order_by("billdate", "waiter__waiter")
        )
        for g in grouped:
            group_sales = sales.filter(
                billdate=g["billdate"],
                waiter__waiter=g["waiter__waiter"]
            )
            report_data.append({
                "group": f"{g['billdate']} - {g['waiter__waiter'] or 'No Waiter'}",
                "items": group_sales,
                "totals": {
                    "total_billamt": g["total_billamt"],
                    "total_discountamt": g["total_discountamt"],
                    "total_adjustment": g["total_adjustment"],
                    "total_netamt": g["total_netamt"],
                }
            })

    # Overall totals
    overall_totals = sales.aggregate(
        total_billamt=Sum("billamt"),
        total_discountamt=Sum("discountamt"),
        total_adjustment=Sum("adjustment"),
        total_netamt=Sum("netamt")
    )

    waiters = HeadWaiter.objects.all()

    context = {
        "report_data": report_data,
        "overall_totals": overall_totals,
        "start_date": start_date,
        "end_date": end_date,
        "waiters": waiters,
        "selected_waiter": waiter_id if waiter_id != "all" else None,
        "report_type": report_type,
    }
    return render(request, "restapp/sale_report.html", context)

def sale_bill(request, billno):
    # Bill master fetch karo
    sale = get_object_or_404(SaleMaster, billno=billno)
    
    # Bill ke saare items fetch karo
    details = SaleDetails.objects.filter(billno=sale)

    context = {
        "sale": sale,
        "details": details,
    }
    return render(request, "restapp/sale_bill.html", context)