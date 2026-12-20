Class PackLedger.Metrics Extends %RegisteredObject
{
ClassMethod Build() As %Status
{
    set sc=##class(%DeepSee.Utils).%BuildCube("SupplyShipmentCube")
    if $$$ISERR(sc) { quit sc }
    set k=##class(SC.Core.Analytics.KPI.KpiDefinition).%New()
    set k.name="PackLedgerLate",k.label="Delivered over 8 hours late (%)",k.type="DeepSee"
    set k.description="Delivered shipments beyond the native eight-hour band by supplier. Dashboard uses strict promise times."
    set k.status="Active",k.baseObject="SupplyShipment",k.issueKpi=0,k.watchingThreshold=10,k.warningThreshold=25
    set d=##class(SC.Core.Analytics.KPI.DeepseeKpiSpec).%New()
    set d.namespace="SC",d.cube="SupplyShipmentCube",d.kpiMeasure="%COUNT",d.valueType="percentage"
    do d.baseConditions.Insert("[status].[H1].[status].&[Delivered]")
    do d.kpiConditions.Insert("[status].[H1].[status].&[Delivered]")
    do d.kpiConditions.Insert("[actualVsCommittedDelivery].[H1].[status].&[Late]")
    set dim=##class(SC.Core.Analytics.KPI.KpiDimension).%New()
    set dim.name="supplier",dim.label="Supplier",dim.cubeDimension="[supplier].[H1].[name]"
    do d.kpiDimensions.Insert(dim)
    set k.deepseeKpiSpec=d
    quit k.%Save()
}
}
