// Sailing yacht: buoyancy on the water plus a wind / sail / rudder model.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/BoxComponent.h"
#include "BuoyancyComponent.h"
#include "SailingTypes.h"
#include "SailingBoat_v2.generated.h"

class ASailingSimulationManager;
class UTextRenderComponent;
class UMaterialInstanceDynamic;

UCLASS()
class SAILINGSIMULATOR_API ASailingBoat_v2 : public AActor
{
	GENERATED_BODY()
	
public:	
	// Sets default values for this actor's properties
	ASailingBoat_v2();
	// Called every frame
	virtual void Tick(float DeltaTime) override;

protected:
	// Called when the game starts or when spawned
	virtual void BeginPlay() override;

public:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Boat")
	UStaticMeshComponent* BoatMesh;

	/** Not used any more: the boat is driven only by wind, sails and rudder. Kept so that Blueprint data is not lost. */
	UPROPERTY(EditAnywhere, Category="Boat|Movement")
	float MaxForwardForce = 2000.0f;

	/** Not used any more, see MaxYawRateDeg. Kept so that Blueprint data is not lost. */
	UPROPERTY(EditAnywhere, Category="Boat|Movement")
	float MaxTurnTorque = 100.0f;

	/** Hard speed limit in cm/s (safety net, the sail model stays far below it). */
	UPROPERTY(EditAnywhere, Category="Boat|Movement")
	float MaxSpeed = 1500.0f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Boat")
	UBuoyancyComponent* BuoyancyComponent;

	// Sterring wheel
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Steering Wheel")
    USceneComponent* SteeringWheelPivot = nullptr;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Steering Wheel")
    UStaticMeshComponent* SteeringWheelVisual = nullptr;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Steering Wheel")
	UBoxComponent* SteeringWheelHitbox = nullptr;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Steering Wheel")
    float MaxSteeringWheelAngle = 450.0f;

    UFUNCTION(BlueprintCallable, Category = "Steering Wheel")
    void SetSteeringWheelAngle(float NewAngle);
	float GetSteeringWheelAngle();

	/** Keyboard test input (-1..1): hauls in (+) or eases (-) both sheets. */
	void SetThrottle(float value);
	/** Keyboard test input (-1..1): rudder. Overrides the steering wheel while it is not zero. */
	void SetSteering(float value);

	// ---------------------------------------------------------------- rig (interactive)

	/** Grab point of the main sheet (szot grota). Move it in the Blueprint to the right place of the cockpit. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Rig")
	UStaticMeshComponent* MainSheetHandle = nullptr;

	/** Grab point of the jib sheet (szot foka). Move it in the Blueprint to the right place of the cockpit. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Rig")
	UStaticMeshComponent* JibSheetHandle = nullptr;

	/** Pivot of the flag (bandera) that shows the apparent wind. Move it in the Blueprint onto the backstay. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Rig")
	USceneComponent* WindFlagPivot = nullptr;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Rig")
	UStaticMeshComponent* WindFlagMesh = nullptr;

	/**
	 * When a handle / the flag still sits at the origin of the boat, place it next to the steering wheel at BeginPlay.
	 * Switch off once the components have been positioned by hand in the Blueprint.
	 */
	UPROPERTY(EditAnywhere, Category = "Rig")
	bool bAutoPlaceRigComponents = true;

	/** Shows "GROT 60%" / "FOK 60%" above the sheet handles. */
	UPROPERTY(EditAnywhere, Category = "Rig")
	bool bShowSheetLabels = true;

	/** How much of a sheet is hauled in: 0 = fully eased, 1 = fully in. */
	UFUNCTION(BlueprintCallable, Category = "Rig")
	void SetSheet(EBoatControl Sheet, float Value);

	UFUNCTION(BlueprintCallable, Category = "Rig")
	void AddSheet(EBoatControl Sheet, float Delta);

	UFUNCTION(BlueprintPure, Category = "Rig")
	float GetSheet(EBoatControl Sheet) const;

	/** Which interactive element the given component belongs to. */
	EBoatControl GetControlForComponent(const UPrimitiveComponent* Component) const;

	/** Finds the interactive element hit by the segment; None when nothing is hit. */
	EBoatControl TraceControls(const FVector& Start, const FVector& End, FVector& OutHitLocation) const;

	/** World location of an interactive element. */
	FVector GetControlLocation(EBoatControl Control) const;

	/**
	 * Geometry of the steering wheel for grabbing it in VR: its centre, its axis and two fixed
	 * directions in the plane of the wheel. An angle measured from RefX towards RefZ grows with the wheel angle.
	 */
	bool GetSteeringWheelFrame(FVector& OutCenter, FVector& OutAxis, FVector& OutRefX, FVector& OutRefZ) const;

	// ---------------------------------------------------------------- hull and sails

	/** Direction of the bow in the space of BoatMesh. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Hull")
	FVector BowAxisLocal = FVector(0.0f, -1.0f, 0.0f);

	/** Lets the hull heel and pitch. Removes the rotation locks set on BoatMesh in the Blueprint. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Hull")
	bool bEnableHeelAndPitch = true;

	/**
	 * Takes the length, the beam and the centre of the hull from the buoyancy pontoons at BeginPlay
	 * (HullLengthCm and HullBeamCm are then overwritten). Switch off to use the two values below as typed in.
	 */
	UPROPERTY(EditAnywhere, Category = "Sailing|Hull")
	bool bAutoHullSizeFromPontoons = true;

	/** Length of the hull on the water, cm. Used to measure the slope of the waves. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Hull", meta = (ClampMin = "100.0"))
	float HullLengthCm = 900.0f;

	/** Beam of the hull on the water, cm. Used to measure the slope of the waves. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Hull", meta = (ClampMin = "50.0"))
	float HullBeamCm = 300.0f;

	/** Displacement used by the sail model, kg (Antila 30 class). Independent of the physics mass. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Hull", meta = (ClampMin = "100.0"))
	float DisplacementKg = 4000.0f;

	/** Linear hull resistance, 1/s. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Hull", meta = (ClampMin = "0.01"))
	float HullLinearResistance = 0.05f;

	/** Quadratic hull resistance, 1/m. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Hull", meta = (ClampMin = "0.0"))
	float HullQuadraticResistance = 0.05f;

	/** Resistance of keel and hull against moving sideways, 1/s. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Hull", meta = (ClampMin = "0.0"))
	float LateralResistance = 3.0f;

	/** Sail areas, m2. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Sails", meta = (ClampMin = "0.0"))
	float MainSailAreaM2 = 24.0f;

	UPROPERTY(EditAnywhere, Category = "Sailing|Sails", meta = (ClampMin = "0.0"))
	float JibAreaM2 = 18.0f;

	/** Angle of the boom / jib to the centre line with the sheet fully in and fully eased, degrees. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Sails", meta = (ClampMin = "0.0", ClampMax = "90.0"))
	float MinSailAngleDeg = 8.0f;

	UPROPERTY(EditAnywhere, Category = "Sailing|Sails", meta = (ClampMin = "0.0", ClampMax = "90.0"))
	float MaxSailAngleDeg = 85.0f;

	/** Sheet position at the start, 0..1. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Sails", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float InitialSheet = 0.6f;

	/** Speed of the keyboard sheet control, 1/s. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Sails", meta = (ClampMin = "0.0"))
	float KeyboardSheetRate = 0.3f;

	/** Yaw rate at full rudder and enough speed, deg/s. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Rudder", meta = (ClampMin = "0.0"))
	float MaxYawRateDeg = 12.0f;

	/** Boat speed (m/s) at which the rudder has its full effect. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Rudder", meta = (ClampMin = "0.1"))
	float RudderFullEffectSpeedMS = 1.5f;

	/** How fast the yaw rate follows the rudder, 1/s. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Rudder", meta = (ClampMin = "0.0"))
	float YawResponse = 2.0f;

	/** How fast the hull turns towards its wanted heel / pitch, 1/s (3 = most of the way within a second). */
	UPROPERTY(EditAnywhere, Category = "Sailing|Attitude", meta = (ClampMin = "0.1", ClampMax = "10.0"))
	float AttitudeResponse = 3.0f;

	/** Fastest heel / pitch movement of the hull, deg/s. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Attitude", meta = (ClampMin = "1.0"))
	float MaxAttitudeRateDeg = 25.0f;

	/**
	 * Factor on the rotational inertia of the hull. Heel and pitch are set by the sailing model, so the
	 * buoyancy and people walking on deck must not be able to turn the hull on their own.
	 */
	UPROPERTY(EditAnywhere, Category = "Sailing|Attitude", meta = (ClampMin = "1.0"))
	float AttitudeInertiaScale = 1000.0f;

	/**
	 * Keeps the buoyancy pontoons level under the hull while it heels and pitches, so that the boat
	 * floats at the same height as it does when it is upright.
	 */
	UPROPERTY(EditAnywhere, Category = "Sailing|Attitude")
	bool bLevelPontoons = true;

	/** How strongly the hull follows the slope of the waves sideways and lengthwise (1 = lies on the water). */
	UPROPERTY(EditAnywhere, Category = "Sailing|Attitude", meta = (ClampMin = "0.0", ClampMax = "2.0"))
	float WaveRollGain = 1.0f;

	UPROPERTY(EditAnywhere, Category = "Sailing|Attitude", meta = (ClampMin = "0.0", ClampMax = "2.0"))
	float WavePitchGain = 1.0f;

	/** Largest pitch caused by the waves, degrees. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Attitude", meta = (ClampMin = "0.0", ClampMax = "45.0"))
	float MaxPitchDeg = 12.0f;

	/** Draws debug lines for hull axes, pontoons and wind. */
	UPROPERTY(EditAnywhere, Category = "Sailing|Debug")
	bool bShowDebug = false;

	// ---------------------------------------------------------------- state for other systems

	/** Horizontal unit vector pointing where the bow points (world space). */
	FVector GetBowDirectionWorld() const;

	/** Unit vector pointing up from the deck (world space). */
	FVector GetHullUpWorld() const;

	/** Heel in degrees, positive when the starboard side goes down. */
	UFUNCTION(BlueprintPure, Category = "Sailing")
	float GetHeelDeg() const { return HeelDeg; }

	/** Pitch in degrees, positive when the bow goes up. */
	UFUNCTION(BlueprintPure, Category = "Sailing")
	float GetPitchDeg() const { return PitchDeg; }

	/** Speed along the bow in knots. */
	UFUNCTION(BlueprintPure, Category = "Sailing")
	float GetSpeedKnots() const { return ForwardSpeedMS * 1.943844f; }

	/** Apparent wind angle in degrees: 0 = from ahead, positive = from starboard. */
	UFUNCTION(BlueprintPure, Category = "Sailing")
	float GetApparentWindAngleDeg() const { return ApparentWindAngleDeg; }

	/** Apparent wind speed in m/s. */
	UFUNCTION(BlueprintPure, Category = "Sailing")
	float GetApparentWindSpeedMS() const { return ApparentWindSpeedMS; }

	/** Short text for the operator's screen. */
	FString GetStatusText() const;

private:
	float ThrottleInput = 0.0f;
	float SteeringInput = 0.0f;

	float SteeringWheelAngle = 0.0f;
	float KeyboardSteeringInput = 0.0f;
	float SteeringWheelInput = 0.0f;

	float MainSheet = 0.6f;
	float JibSheet = 0.6f;

	// Measured each tick
	float HeelDeg = 0.0f;
	float PitchDeg = 0.0f;
	float ForwardSpeedMS = 0.0f;
	float ApparentWindAngleDeg = 0.0f;
	float ApparentWindSpeedMS = 0.0f;
	FVector ApparentWindFlowDir = FVector::ForwardVector;

	// Attitude model state
	float SailHeelDeg = 0.0f;
	float WaveHeelDeg = 0.0f;
	float WavePitchDeg = 0.0f;

	/** Pontoon positions as authored in the Blueprint, in the space of BoatMesh. */
	TArray<FVector> BasePontoonLocations;

	/** Centre of the hull on the water, in the space of BoatMesh. */
	FVector HullCenterLocal = FVector::ZeroVector;

	/** Up direction of the hull in the space of BoatMesh, captured while the boat is level at BeginPlay. */
	FVector UpAxisLocal = FVector::UpVector;

	float FlagFlutterTime = 0.0f;
	int32 LabelPercentMain = -1;
	int32 LabelPercentJib = -1;

	UPROPERTY(Transient)
	TObjectPtr<ASailingSimulationManager> Manager = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UTextRenderComponent> MainSheetLabel = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UTextRenderComponent> JibSheetLabel = nullptr;

	/** Components of the Blueprint tagged "WindIndicator" (telltales and the like). */
	UPROPERTY(Transient)
	TArray<TObjectPtr<USceneComponent>> TaggedWindIndicators;

	void ApplySpeedLimit();
	void DrawPontoons();
	void UpdateSteeringValue();

	void SetupRigComponents();
	void CacheHullFromPontoons();
	void LevelPontoons(const FVector& HullUp);
	UTextRenderComponent* CreateSheetLabel(UStaticMeshComponent* Handle);
	void UpdateSailing(float DeltaTime);
	FVector ComputeSailForce(float AreaM2, float Sheet, float AbsWindAngleDeg, float WindSpeedMS, const FVector& FlowDir, const FVector& Fwd, const FVector& Lee) const;
	bool SampleWaterHeight(const FVector& WorldLocation, float& OutHeight) const;
	void UpdateWindIndicators(float DeltaTime);
	void UpdateSheetLabels();
	void DrawDebug(const FVector& Fwd, const FVector& Star) const;
};
