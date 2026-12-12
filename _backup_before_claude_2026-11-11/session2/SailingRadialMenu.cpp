#include "SailingRadialMenu.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

namespace SailingRadialMenuConstants
{
	const int32 NumSectors = 4;

	void ConfigureVisual(UStaticMeshComponent* Component, UStaticMesh* Mesh)
	{
		Component->SetStaticMesh(Mesh);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component->SetGenerateOverlapEvents(false);
		Component->SetCastShadow(false);
		Component->SetCanEverAffectNavigation(false);
	}

	void Tint(UStaticMeshComponent* Component, const FLinearColor& Color)
	{
		if (!Component)
		{
			return;
		}
		if (UMaterialInstanceDynamic* Material = Component->CreateAndSetMaterialInstanceDynamic(0))
		{
			Material->SetVectorParameterValue(TEXT("Color"), Color);
		}
	}
}

ASailingRadialMenu::ASailingRadialMenu()
{
	PrimaryActorTick.bCanEverTick = false;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));

	// The menu lies in the local YZ plane and is read from the side its X axis points to.
	// Seen from there, "right" is -Y and "up" is +Z.
	MenuRoot = CreateDefaultSubobject<USceneComponent>(TEXT("MenuRoot"));
	RootComponent = MenuRoot;

	const float Diameter = RadiusCm * 2.0f;

	// The basic cylinder is 100 cm wide and 100 cm high along Z; pitching it by 90 degrees lays it flat on the YZ plane.
	Disc = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Disc"));
	Disc->SetupAttachment(MenuRoot);
	Disc->SetRelativeLocation(FVector(-1.0f, 0.0f, 0.0f));
	Disc->SetRelativeRotation(FRotator(90.0f, 0.0f, 0.0f));
	Disc->SetRelativeScale3D(FVector(Diameter / 100.0f, Diameter / 100.0f, 0.01f));
	SailingRadialMenuConstants::ConfigureVisual(Disc, CylinderMesh.Object);

	// Two bars crossing in the middle split the disc into the top, right, bottom and left sector.
	DividerA = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DividerA"));
	DividerA->SetupAttachment(MenuRoot);
	DividerA->SetRelativeLocation(FVector(0.2f, 0.0f, 0.0f));
	DividerA->SetRelativeRotation(FRotator(0.0f, 0.0f, 45.0f));
	DividerA->SetRelativeScale3D(FVector(0.008f, 0.012f, Diameter / 100.0f));
	SailingRadialMenuConstants::ConfigureVisual(DividerA, CubeMesh.Object);

	DividerB = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DividerB"));
	DividerB->SetupAttachment(MenuRoot);
	DividerB->SetRelativeLocation(FVector(0.2f, 0.0f, 0.0f));
	DividerB->SetRelativeRotation(FRotator(0.0f, 0.0f, -45.0f));
	DividerB->SetRelativeScale3D(FVector(0.008f, 0.012f, Diameter / 100.0f));
	SailingRadialMenuConstants::ConfigureVisual(DividerB, CubeMesh.Object);

	// Centres of the sectors, clockwise from the top as seen by the user.
	const float SectorOffset = RadiusCm * 0.6f;
	const FVector SectorCenters[SailingRadialMenuConstants::NumSectors] =
	{
		FVector(0.0f, 0.0f, SectorOffset),    // top: resume
		FVector(0.0f, -SectorOffset, 0.0f),   // right: volume up
		FVector(0.0f, 0.0f, -SectorOffset),   // bottom: end simulation
		FVector(0.0f, SectorOffset, 0.0f)     // left: volume down
	};

	const TCHAR* const SectorTexts[SailingRadialMenuConstants::NumSectors] =
	{
		TEXT("WZNOW"),
		TEXT("GLOSNOSC +"),
		TEXT("ZAKONCZ"),
		TEXT("GLOSNOSC -")
	};

	const float HighlightDiameter = RadiusCm * 0.62f;

	for (int32 Index = 0; Index < SailingRadialMenuConstants::NumSectors; ++Index)
	{
		UStaticMeshComponent* Highlight = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("SectorHighlight%d"), Index));
		Highlight->SetupAttachment(MenuRoot);
		Highlight->SetRelativeLocation(SectorCenters[Index] + FVector(-0.3f, 0.0f, 0.0f));
		Highlight->SetRelativeRotation(FRotator(90.0f, 0.0f, 0.0f));
		Highlight->SetRelativeScale3D(FVector(HighlightDiameter / 100.0f, HighlightDiameter / 100.0f, 0.012f));
		Highlight->SetVisibility(false);
		SailingRadialMenuConstants::ConfigureVisual(Highlight, CylinderMesh.Object);
		SectorHighlights.Add(Highlight);

		UTextRenderComponent* Label = CreateDefaultSubobject<UTextRenderComponent>(*FString::Printf(TEXT("SectorLabel%d"), Index));
		Label->SetupAttachment(MenuRoot);
		Label->SetRelativeLocation(SectorCenters[Index] + FVector(1.0f, 0.0f, 0.0f));
		Label->SetHorizontalAlignment(EHTA_Center);
		Label->SetVerticalAlignment(EVRTA_TextCenter);
		Label->SetWorldSize(2.6f);
		Label->SetTextRenderColor(FColor::White);
		Label->SetText(FText::FromString(SectorTexts[Index]));
		Label->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Label->SetCastShadow(false);
		SectorLabels.Add(Label);
	}

	SetActorHiddenInGame(true);
}

void ASailingRadialMenu::BeginPlay()
{
	Super::BeginPlay();

	SailingRadialMenuConstants::Tint(Disc, FLinearColor(0.02f, 0.03f, 0.05f));
	SailingRadialMenuConstants::Tint(DividerA, FLinearColor(0.8f, 0.8f, 0.8f));
	SailingRadialMenuConstants::Tint(DividerB, FLinearColor(0.8f, 0.8f, 0.8f));
	for (UStaticMeshComponent* Highlight : SectorHighlights)
	{
		SailingRadialMenuConstants::Tint(Highlight, FLinearColor(0.0f, 0.6f, 0.1f));
	}

	SetActorHiddenInGame(!bMenuVisible);
}

void ASailingRadialMenu::ShowAt(const FVector& Location, const FVector& ViewerLocation)
{
	FVector ToViewer = ViewerLocation - Location;
	if (!ToViewer.Normalize())
	{
		ToViewer = FVector::ForwardVector;
	}

	SetActorLocationAndRotation(Location, ToViewer.Rotation());
	SetHighlightedSector(INDEX_NONE);
	bMenuVisible = true;
	SetActorHiddenInGame(false);
}

void ASailingRadialMenu::HideMenu()
{
	bMenuVisible = false;
	SetHighlightedSector(INDEX_NONE);
	SetActorHiddenInGame(true);
}

int32 ASailingRadialMenu::UpdatePointer(const FVector& RayOrigin, const FVector& RayDirection, FVector& OutPlaneHit, bool& bOutOnPlane)
{
	bOutOnPlane = false;
	int32 Sector = INDEX_NONE;

	if (bMenuVisible)
	{
		const FVector Normal = GetActorForwardVector();
		const FVector Center = GetActorLocation();
		const double Denominator = FVector::DotProduct(RayDirection, Normal);

		if (FMath::Abs(Denominator) > 1.e-3)
		{
			const double Distance = FVector::DotProduct(Center - RayOrigin, Normal) / Denominator;
			if (Distance > 0.0)
			{
				OutPlaneHit = RayOrigin + RayDirection * Distance;
				bOutOnPlane = true;

				// Seen by the user, "right" is -Y and "up" is +Z of the menu.
				const FVector Local = GetActorTransform().InverseTransformPosition(OutPlaneHit);
				const double Right = -Local.Y;
				const double Upward = Local.Z;
				const double Radius = FMath::Sqrt(Right * Right + Upward * Upward);

				if (Radius >= InnerRadiusCm && Radius <= RadiusCm)
				{
					const double AngleDeg = FMath::RadiansToDegrees(FMath::Atan2(Upward, Right));
					if (AngleDeg >= 45.0 && AngleDeg < 135.0)
					{
						Sector = static_cast<int32>(ESailingMenuSector::Resume);
					}
					else if (AngleDeg >= -45.0 && AngleDeg < 45.0)
					{
						Sector = static_cast<int32>(ESailingMenuSector::VolumeUp);
					}
					else if (AngleDeg >= -135.0 && AngleDeg < -45.0)
					{
						Sector = static_cast<int32>(ESailingMenuSector::EndSimulation);
					}
					else
					{
						Sector = static_cast<int32>(ESailingMenuSector::VolumeDown);
					}
				}
			}
		}
	}

	SetHighlightedSector(Sector);
	return Sector;
}

void ASailingRadialMenu::SetHighlightedSector(int32 Sector)
{
	if (Sector == HighlightedSector)
	{
		return;
	}

	HighlightedSector = Sector;
	for (int32 Index = 0; Index < SectorHighlights.Num(); ++Index)
	{
		if (SectorHighlights[Index])
		{
			SectorHighlights[Index]->SetVisibility(Index == Sector);
		}
	}
}
