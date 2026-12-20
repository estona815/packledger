Class PackLedger.Sync Extends %RegisteredObject
{
ClassMethod Load(path As %String) As %Status
{
    set s=##class(%Stream.FileCharacter).%New()
    set sc=s.LinkToFile(path)
    if $$$ISERR(sc) { quit sc }
    set r=##class(%SQL.Statement).%ExecDirect(,"SELECT COUNT(*) AS N FROM SC_Data.SupplyShipment")
    if 'r.%Next() { quit $$$ERROR($$$GeneralError,"Shipment table unavailable") }
    if r.N { quit $$$ERROR($$$GeneralError,"Requires empty demo shipments") }
    tstart
    while 's.AtEnd {
        set l=s.ReadLine()
        continue:l=""
        set a=##class(SC.Data.SupplyShipment).%New()
        set a.uid=$piece(l,"|",1),a.supplierId=$piece(l,"|",2),a.purchaseOrder=$piece(l,"|",3)
        set a.status=$piece(l,"|",4),a.committedTimeOfArrival=$piece(l,"|",5),a.deliveredDateTime=$piece(l,"|",6),a.actualTimeOfArrival=$piece(l,"|",6)
        set sc=a.%Save()
        quit:$$$ISERR(sc)
    }
    if $$$ISOK(sc) { tcommit } else { trollback 1 }
    quit sc
}

ClassMethod Alert(path As %String) As %Status
{
    set s=##class(%Stream.FileCharacter).%New()
    set sc=s.LinkToFile(path)
    if $$$ISERR(sc) { quit sc }
    set w=##class(%DynamicObject).%FromJSON(s)
    if w.status'="ok" { quit $$$ERROR($$$GeneralError,"Weather unavailable") }
    if 'w.issues.%Size() { quit 1 }
    set i=w.issues.%Get(0)
    set r=##class(%SQL.Statement).%ExecDirect(,"SELECT COUNT(*) AS N FROM SC_Data.Issue WHERE uid=?",i.id)
    if 'r.%Next() { quit $$$ERROR($$$GeneralError,"Issue query failed") }
    if r.N { quit 1 }
    set a=##class(SC.Data.Issue).%New()
    set a.uid=i.id,a.description=i.title,a.source="PackLedger",a.status="open",a.severity=2
    set a.impactedObjectId=i.%Get("location_id"),a.issueCategory="Humidity",a.issueData=i.%ToJSON()
    quit a.%Save()
}
}
