from collections import defaultdict
from datetime import date, timedelta

import numpy as np
from dateutil import parser
from django.shortcuts import render
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Property, Reservation, Review


# Parse date query param
def parse_date(s, default=None):
    if not s:
        return default
    try:
        return parser.parse(s).date()
    except Exception:
        return default


# Frontend main view
def index(request):
    properties = Property.objects.all().order_by("property_name")
    return render(request, "dashboard/index.html", {"properties": properties})


# API: Revenue time-series and by property
class RevenueAPIView(APIView):
    """
    Query params:
      - start: YYYY-MM-DD
      - end: YYYY-MM-DD
      - properties: comma separated property_ids or 'all'
      - allocation: 'check_in' | 'check_out' | 'nightly'  (default nightly)
    """

    def get(self, request):
        start = parse_date(request.GET.get("start"), default=date(2023, 1, 1))
        end = parse_date(request.GET.get("end"), default=date(2025, 9, 1))
        props = request.GET.get("properties")
        allocation = request.GET.get("allocation", "nightly")

        qs = Reservation.objects.filter(check_in__lte=end, check_out__gte=start)
        if props and props.lower() != "all":
            ids = [int(x) for x in props.split(",") if x.strip().isdigit()]
            qs = qs.filter(property__property_id__in=ids)

        # by default use nightly prorating: allocate revenue across nights [check_in, check_out)
        # build daily buckets
        daily = defaultdict(float)
        property_totals = defaultdict(float)
        property_stays = defaultdict(int)

        for r in qs:
            # clamp reservation to requested window
            # res_start = max(r.check_in, start)
            # res_end = min(r.check_out, end)
            total_nights = (r.check_out - r.check_in).days
            if total_nights <= 0:
                continue

            # Calculate prorated revenue for the date range
            prorated_revenue = 0.0

            if allocation == "check_in":
                # allocate entire revenue to check_in date
                if start <= r.check_in <= end:
                    daily[r.check_in] += r.reservation_revenue
                    prorated_revenue = r.reservation_revenue
                    property_stays[r.property.property_id] += 1
            elif allocation == "check_out":
                if start <= r.check_out <= end:
                    daily[r.check_out] += r.reservation_revenue
                    prorated_revenue = r.reservation_revenue
                    property_stays[r.property.property_id] += 1
            else:
                # nightly prorate across nights (the recommended default)
                nightly = r.reservation_revenue / total_nights
                # allocate to each night (check_in ... check_out-1)
                current = r.check_in
                nights_in_range = 0
                for i in range(total_nights):
                    day = current + timedelta(days=i)
                    if day < start or day > end:
                        continue
                    daily[day] += nightly
                    nights_in_range += 1
                prorated_revenue = nightly * nights_in_range
                property_stays[r.property.property_id] += 1

            # Add only the prorated revenue that falls within the date range
            property_totals[r.property.property_id] += prorated_revenue

        # build time series daily between start and end
        ts = []
        cur = start
        while cur <= end:
            ts.append(
                {"date": cur.isoformat(), "revenue": round(daily.get(cur, 0.0), 2)}
            )
            cur += timedelta(days=1)

        # property bar data
        property_data = []
        for p_id, total in property_totals.items():
            property_data.append(
                {
                    "property_id": p_id,
                    "property_name": Property.objects.get(
                        property_id=p_id
                    ).property_name,
                    "revenue": round(total, 2),
                    "stays": property_stays.get(p_id, 0),
                }
            )
        # rank by revenue desc
        property_data = sorted(property_data, key=lambda x: x["revenue"], reverse=True)

        return Response(
            {
                "time_series": ts,
                "by_property": property_data,
            }
        )


# API: Maintenance lost income
class MaintenanceAPIView(APIView):
    """
    Compute lost income due to maintenance blocks in the selected period.
    Model used: expected_revenue_per_day = (historical_revenue / historical_booked_nights)
    For each property, expected_revenue_per_day * blocked_days (clamped to requested period)
    Query params: start, end, properties
    """

    def get(self, request):
        start = parse_date(request.GET.get("start"), default=date(2023, 1, 1))
        end = parse_date(request.GET.get("end"), default=date(2025, 9, 1))
        props = request.GET.get("properties")

        qs_props = Property.objects.all()
        if props and props.lower() != "all":
            ids = [int(x) for x in props.split(",") if x.strip().isdigit()]
            qs_props = qs_props.filter(property_id__in=ids)

        results = []
        grand_total = 0.0

        for p in qs_props:
            # historical revenue and booked nights across all reservations for that property
            reservations = p.reservations.all()
            total_revenue = 0.0
            total_nights = 0
            for r in reservations:
                nights = (r.check_out - r.check_in).days
                if nights > 0:
                    total_revenue += r.reservation_revenue
                    total_nights += nights
            if total_nights > 0:
                expected_rev_per_day = total_revenue / total_nights
            else:
                expected_rev_per_day = 0.0

            # maintenance blocks intersecting the selected window
            lost = 0.0
            total_blocked = 0
            for m in p.maintenance_blocks.filter(
                end_date__gte=start, start_date__lte=end
            ):
                # blocked days overlapping
                m_start = max(m.start_date, start)
                m_end = min(m.end_date, end)
                overlap_days = (m_end - m_start).days + 1
                if overlap_days < 0:
                    overlap_days = 0
                lost += expected_rev_per_day * overlap_days
                total_blocked += overlap_days

            results.append(
                {
                    "property_id": p.property_id,
                    "property_name": p.property_name,
                    "expected_rev_per_day": round(expected_rev_per_day, 2),
                    "blocked_days": total_blocked,
                    "lost_income": round(lost, 2),
                }
            )
            grand_total += lost

        results = sorted(results, key=lambda x: x["lost_income"], reverse=True)
        return Response(
            {"total_lost_income": round(grand_total, 2), "by_property": results}
        )


# API: Reviews over time
class ReviewsAPIView(APIView):
    """
    Returns monthly average rating and counts for filtered properties and period.
    Query params: start, end, properties
    """

    def get(self, request):
        start = parse_date(request.GET.get("start"), default=date(2023, 1, 1))
        end = parse_date(request.GET.get("end"), default=date(2025, 9, 1))
        props = request.GET.get("properties")

        reviews = Review.objects.filter(review_date__gte=start, review_date__lte=end)
        if props and props.lower() != "all":
            ids = [int(x) for x in props.split(",") if x.strip().isdigit()]
            reviews = reviews.filter(property__property_id__in=ids)

        # bucket by YYYY-MM
        buckets = {}
        for r in reviews:
            key = r.review_date.strftime("%Y-%m")
            if key not in buckets:
                buckets[key] = {"sum": 0.0, "count": 0}
            buckets[key]["sum"] += r.rating
            buckets[key]["count"] += 1

        series = []
        # produce months from start to end
        cur = date(start.year, start.month, 1)
        while cur <= end:
            key = cur.strftime("%Y-%m")
            entry = {"month": key, "avg_rating": None, "count": 0}
            if key in buckets and buckets[key]["count"] > 0:
                entry["avg_rating"] = round(
                    buckets[key]["sum"] / buckets[key]["count"], 2
                )
                entry["count"] = buckets[key]["count"]
            series.append(entry)
            # next month
            if cur.month == 12:
                cur = date(cur.year + 1, 1, 1)
            else:
                cur = date(cur.year, cur.month + 1, 1)

        return Response({"series": series})


# API: Lead time with histogram and p90
class LeadTimeAPIView(APIView):
    """
    Query params: start, end, properties, bins (default 20)
    Returns:
      - overall median and p90
      - per-property median and p90
      - histogram buckets (counts)
    """

    def get(self, request):
        start = parse_date(request.GET.get("start"), default=date(2023, 1, 1))
        end = parse_date(request.GET.get("end"), default=date(2025, 9, 1))
        props = request.GET.get("properties")
        bins = int(request.GET.get("bins", 20))

        qs = Reservation.objects.filter(
            reservation_date__gte=start, reservation_date__lte=end
        )
        if props and props.lower() != "all":
            ids = [int(x) for x in props.split(",") if x.strip().isdigit()]
            qs = qs.filter(property__property_id__in=ids)

        lead_days_all = []
        per_prop = defaultdict(list)
        for r in qs:
            ld = (r.check_in - r.reservation_date).days
            # skip nonsensical negative lead days
            if ld < 0:
                continue
            lead_days_all.append(ld)
            per_prop[r.property.property_id].append(ld)

        def stats(arr):
            if not arr:
                return {"median": None, "p90": None}
            med = float(np.median(arr))
            p90 = float(np.percentile(arr, 90))
            return {"median": round(med, 2), "p90": round(p90, 2)}

        overall_stats = stats(lead_days_all)

        per_property_stats = []
        for pid, arr in per_prop.items():
            per_property_stats.append(
                {
                    "property_id": pid,
                    "property_name": Property.objects.get(
                        property_id=pid
                    ).property_name,
                    **stats(arr),
                    "count": len(arr),
                }
            )

        # histogram
        hist = {"bins": [], "counts": []}
        if lead_days_all:
            counts, edges = np.histogram(lead_days_all, bins=bins)
            hist["bins"] = [int(e) for e in edges.tolist()]
            hist["counts"] = [int(c) for c in counts.tolist()]

        return Response(
            {
                "overall": overall_stats,
                "by_property": per_property_stats,
                "histogram": hist,
            }
        )
